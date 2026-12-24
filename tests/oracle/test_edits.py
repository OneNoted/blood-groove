import json
import random
import struct
from fractions import Fraction

from reference import TOTAL, Case, call, groove, metadata, noise, query, raw_pcm, write_wave


def mixed(edit, pcm, channels, bits):
    width = bits // 8
    output = []
    for clip in edit["cuts"]:
        join, head, tail = [clip.get(k, 0) for k in ("join", "fade_in", "fade_out")]
        length = clip["end"] - clip["start"]
        offset = len(output) - join
        for i in range(length):
            source = clip["end"] - i - 1 if clip.get("reverse") else clip["start"] + i
            scale = Fraction(clip.get("gain", 1000), 1000)
            if i < head:
                scale *= Fraction(i, max(head - 1, 1))
            if length - i <= tail:
                scale *= Fraction(length - i - 1, max(tail - 1, 1))
            frame = []
            for channel in range(channels):
                start = (source * channels + channel) * width
                sample = int.from_bytes(pcm[start:start + width], "little", signed=True) * scale
                if i < join:
                    sample = (sample * (i + 1) + output[offset + i][channel] * (join - i)) / (join + 1)
                frame.append(sample)
            if i < join:
                output[offset + i] = frame
            else:
                output.append(frame)
    rounded = [int(abs(v) + Fraction(1, 2)) * (-1 if v < 0 else 1) for frame in output for v in frame]
    return b"".join(v.to_bytes(width, "little", signed=True) for v in rounded)


class Edits(Case):
    def test_whole_frames_are_copied_and_edges_coded_again(self):
        for start, end, line in [(1024, 8192, b"7 frames copied unchanged, 0 coded anew"), (1020, 7311, b"5 frames copied unchanged, 2 coded anew"),
                                 (TOTAL - 1, "end", b"0 frames copied unchanged, 1 coded anew")]:
            path = self.work / f"cut-{start}.flac"
            self.assertIn(line, groove("cut", self.flac, path, start, end))
            self.assertDecodes(path, self.pcm[start * 4:TOTAL * 4 if end == "end" else end * 4])
            self.assertEqual(call("metaflac", "--show-tag=ARTIST", path), call("metaflac", "--show-tag=ARTIST", self.flac))

    def test_joined_parts_follow_the_plan(self):
        path, again = self.work / "joined.flac", self.work / "again.flac"
        pieces = [f"{self.flac}@0:00.005-0:00.1", f"{self.wav}@{TOTAL - 1}-end", f"{self.flac}@0-2", f"{self.flac}@4000-end"]
        plan = query("join", *pieces)
        expected = self.pcm[221 * 4:4410 * 4] + self.pcm[-4:] + self.pcm[:8] + self.pcm[4000 * 4:]
        self.assertEqual([p["output"] for p in plan["pieces"]], [0, 4189, 4190, 4192])
        self.assertEqual(plan["samples"] * 4, len(expected))
        groove("join", *pieces, "-o", path)
        self.assertDecodes(path, expected)
        groove("join", f"{path}@300-6000", f"{self.flac}@4096-end", "-o", again)
        self.assertDecodes(again, expected[1200:24000] + self.pcm[4096 * 4:])

    def test_a_join_that_fails_leaves_nothing(self):
        other = self.work / "other.flac"
        call("flac", "-fs", "-o", other, write_wave(self.work / "other.wav", self.pcm[:200], rate=48000))
        target = self.work / "none.flac"
        groove("join", self.flac, other, "-o", target, code=2)
        groove("cut", self.flac, target, 0, 9999, code=2)
        groove("join", self.flac, f"{self.damaged(self.flac, 'bad.flac', [8])}@1000-end", "-o", target, code=2)
        self.assertEqual(list(self.work.glob("none*")), [])

    def test_compare_finds_every_changed_sample(self):
        values = bytearray(self.pcm)
        for position, channel, delta in [(1023, 1, -3), (1024, 0, 29), (1024, 1, 47), (9111, 0, -17)]:
            at = position * 4 + channel * 2
            struct.pack_into("<h", values, at, struct.unpack_from("<h", self.pcm, at)[0] + delta)
        found = json.loads(groove("compare", self.flac, write_wave(self.work / "changed.wav", values), "--json", code=1))
        self.assertEqual([found["equal"], found["changed"], found["compared"]], [False, 3, TOTAL])
        self.assertEqual([found["first"]["sample"], found["first"]["channel"]], [1023, 1])
        self.assertEqual(found["channels"], [{"changed": 2, "peak": 29}, {"changed": 2, "peak": 47}])
        self.assertTrue(query("compare", self.flac, self.wav)["equal"])

    def render(self, source, edit, pcm, channels, bits):
        recipe, target = self.work / f"cuts-{bits}.json", self.work / f"cuts-{bits}.flac"
        recipe.write_text(json.dumps(edit))
        plan = query("montage", source, recipe)
        groove("montage", source, recipe, "-o", target)
        self.assertEqual(json.loads(groove("montage", target)), plan["edit"])
        self.assertDecodes(target, mixed(edit, pcm, channels, bits), bits)
        query("verify", target)
        return target

    def test_a_montage_equals_exact_rational_arithmetic(self):
        edit = dict(version=1, title="Night flight", rate=44100, samples=TOTAL, region=dict(start=64, end=9100), cuts=[
            dict(start=211, end=4561, gain=750, fade_in=65), dict(start=132, end=5117, reverse=True, join=511, fade_out=129),
            dict(start=5000, end=8999, join=127, gain=875)])
        target = self.render(self.flac, edit, self.pcm, 2, 16)
        saved = self.work / "saved.json"
        saved.write_bytes(groove("montage", target))
        groove("montage", self.wav, saved, "-o", self.work / "replay.flac")
        groove("compare", target, self.work / "replay.flac")
        saved.write_bytes(groove("montage", self.flac, saved, "--slice", "300", "3000"))
        groove("montage", self.flac, saved, "-o", self.work / "slice.flac")
        self.assertDecodes(self.work / "slice.flac", raw_pcm(target)[300 * 4:3000 * 4])
        for channels, bits in [(1, 8), (6, 24), (2, 32)]:
            raw = noise(channels, bits, 1705, "noise")
            source = write_wave(self.work / f"source-{bits}.wav", raw, channels, bits, 32000)
            self.render(source, dict(version=1, title="Precision", rate=32000, samples=1705, region=dict(start=0, end=1705), cuts=[
                dict(start=10, end=990, reverse=True, gain=500), dict(start=200, end=1690, join=255, fade_in=129),
                dict(start=0, end=300, join=300), dict(start=0, end=1)]), raw, channels, bits)

    def test_256_overlapping_envelopes_round_like_fractions(self):
        rng = random.Random(8908)
        raw = struct.pack("<512i", 750, -750, 100, -100, -(2**31), 2**31 - 1, *[rng.randrange(-(2**31), 2**31) for _ in range(506)])
        cuts, free = [dict(start=0, end=2, gain=18), dict(start=2, end=4, gain=145)], 0
        while len(cuts) < 256:
            length = rng.randrange(3, 96)
            join, head = rng.randint(0, min(free, length)), rng.randint(0, length)
            start = rng.randrange(512 - length)
            cuts.append(dict(start=start, end=start + length, join=join, fade_in=head, fade_out=rng.randint(0, length - head),
                             gain=rng.randint(0, 1000), reverse=rng.choice([True, False])))
            free = length - join
        source = write_wave(self.work / "quantization.wav", raw, 1, 32, 48000)
        self.render(source, dict(version=1, title="Half samples", rate=48000, samples=512, region=dict(start=0, end=512), cuts=cuts), raw, 1, 32)

    def test_an_album_splits_into_its_tracks_again(self):
        other = bytes(reversed(self.pcm))
        alternate = write_wave(self.work / "separate.wav", other)
        manifest, master = self.work / "album.json", self.work / "master.flac"
        manifest.write_text(json.dumps({"title": "Niebla", "artists": ["Río", "Pau"], "tracks": [
            {"title": "Uno", "clips": [{"input": 1, "end": "2051"}]},
            {"title": "Dos", "silence": "21", "pickup": "5", "indices": ["40", "3500"], "artists": ["Lua"],
             "clips": [{"input": 2, "start": "13", "end": "1650"}, {"input": 1, "start": "5131"}]},
            {"title": "Tres", "silence": "16385", "clips": [{"input": 1, "end": "3"}]},
            {"title": "Cuatro", "silence": "5", "clips": [{"input": 2, "end": "4"}]}]}))
        plan = query("album", manifest, self.flac, alternate)
        self.assertFalse(master.exists())
        groove("album", manifest, self.flac, alternate, "-o", master)
        self.assertEqual(plan["sheet"], query("cues", master))
        tracks = [self.pcm[:2051 * 4], bytes(21 * 4) + other[13 * 4:1650 * 4] + self.pcm[5131 * 4:], bytes(16385 * 4) + self.pcm[:12], bytes(20) + other[:16]]
        self.assertDecodes(master, b"".join(tracks))
        cue = call("metaflac", "--export-cuesheet-to=-", master).decode()
        for index in ("INDEX 00 2051", "INDEX 01 2077", "INDEX 02 2117", "INDEX 03 5577"):
            self.assertIn(index, cue)
        groove("split", master, "-o", self.work / "song")
        for i, (samples, title) in enumerate(zip(tracks, ["Uno", "Dos", "Tres", "Cuatro"])):
            path = self.work / f"song-{i + 1:02}.flac"
            self.assertDecodes(path, samples)
            self.assertEqual(call("metaflac", "--show-tag=title", path).decode().strip(), f"TITLE={title}")
            artists = call("metaflac", "--show-tag=artist", path).decode().splitlines()
            self.assertEqual(artists, ["ARTIST=Lua"] if i == 1 else ["ARTIST=Río", "ARTIST=Pau"])

    def recover(self, name, data, pcm, gaps):
        source, result = self.work / f"{name}.flac", self.work / f"{name}-fixed.flac"
        source.write_bytes(data)
        report = query("salvage", source)
        self.assertEqual([(g["start"], g["end"]) for g in report["damage"] if g["start"] != g["end"]], gaps)
        count = sum(b - a for a, b in gaps)
        self.assertEqual([report["missing"], report["intact"] + count], [count, len(pcm) // 4])
        if count:
            groove("salvage", source, "--silence", count - 1, "-o", result, code=2)
            self.assertFalse(result.exists())
        groove("salvage", source, "--silence", count, "-o", result)
        expected = bytearray(pcm)
        for a, b in gaps:
            expected[4 * a:4 * b] = bytes(4 * (b - a))
        self.assertDecodes(result, bytes(expected))
        tag = call("metaflac", "--show-tag=GROOVE_SILENCE", result)
        self.assertEqual(json.loads(tag.split(b"=", 1)[1]) if tag else [], [{"start": a, "end": b} for a, b in gaps])
        return result

    def test_salvage_keeps_every_intact_frame(self):
        rows = query("frames", self.flac)
        at = [r["at"] for r in rows] + [self.flac.stat().st_size]
        raw = self.flac.read_bytes()
        broken = bytearray(raw)
        broken[at[1] - 1] ^= 1
        broken[at[3]] = broken[at[4]] = 0
        broken[-1] ^= 1
        self.recover("three", broken, self.pcm, [(0, 1024), (3072, 5120), (8192, TOTAL)])
        self.recover("removed", raw[:at[5]] + raw[at[6]:], self.pcm, [(5120, 6144)])
        self.recover("truncated", raw[:at[8] + 14], self.pcm, [(8192, TOTAL)])
        self.recover("shifted", raw[:at[2]] + bytes(65535 - at[2] + at[0]) + raw[at[2]:] + b"tail", self.pcm, [])
        self.recover("doubled", raw[:at[4]] + raw[at[3]:], self.pcm, [])

    def test_two_damaged_copies_make_one_whole(self):
        alternate = self.work / "alternate.flac"
        call("flac", "-sf", "-b", "576", "-o", alternate, self.wav)
        primary, backup = self.damaged(self.flac, "primary.flac", [0, 4, 8]), self.damaged(alternate, "backup.flac", [3, 9, 10])
        filled = self.work / "filled.flac"
        groove("salvage", primary, "--silence", "2993", "-o", filled)
        expected = [{"start": 0, "end": 1024}, {"start": 4096, "end": 5120}, {"start": 8192, "end": TOTAL}]
        for i, left in enumerate([primary, filled]):
            plan, result = query("reconcile", left, backup), self.work / f"whole-{i}.flac"
            self.assertEqual([plan["ready"], plan["repairs"], plan["borrowed"], plan["primary_only"], plan["shared"]], [True, expected, 2993, 1728, 4416])
            groove("reconcile", left, backup, "-o", result)
            self.assertDecodes(result, self.pcm)
            self.assertEqual(json.loads(call("metaflac", "--show-tag=GROOVE_RESTORED", result).split(b"=", 1)[1]), expected)
        plan = json.loads(groove("reconcile", primary, self.damaged(alternate, "common.flac", [7]), "--json"))
        self.assertEqual([plan["ready"], plan["holes"]], [False, [{"start": 4096, "end": 4608}]])
        groove("reconcile", primary, self.work / "common.flac", "-o", self.work / "none.flac", code=2)
        self.assertEqual(list(self.work.glob("none*")), [])

    def test_two_devices_line_up_to_the_sample(self):
        rng = random.Random(4809)
        guide = [rng.randrange(-32768, 32768) for _ in range(16534)]
        late = [0] * 37 + [-x * 127 + 990 + rng.randrange(-6666, 6667) for x in guide]
        def as24(value): return value.to_bytes(3, "little", signed=True)
        left = write_wave(self.work / "left.wav", b"".join(struct.pack("<hh", 5, x) for x in guide), rate=32000)
        right = write_wave(self.work / "right.wav", b"".join(map(as24, late)), 1, 24, 32000)
        options = ["--checks", "4", "--pair", "1", "0", "--search", "64"]
        report, pair = query("align", left, right, *options), self.work / "pair.flac"
        self.assertEqual([report["shift"], report["status"], report["samples"], report["survey"]["change_ppm"]], [37, "distinct", len(guide), 0])
        groove("align", left, right, *options, "-o", pair)
        self.assertDecodes(pair, b"".join(as24(x << 8) + as24(y) for x, y in zip(guide, late[37:], strict=True)), 24)
        slipped = write_wave(self.work / "slipped.wav", b"".join(map(as24, late[:8266] + [0, 0] + late[8266:])), 1, 24, 32000)
        self.assertEqual(query("align", left, slipped, *options)["status"], "moving")
        groove("align", left, slipped, *options, "-o", self.work / "none.flac", code=2)
        one, two = self.work / "one.flac", self.work / "two.flac"
        groove("solo", self.wav, one, "0")
        groove("solo", self.flac, two, "1")
        groove("align", one, two, "--shift", "0", "-o", self.work / "glued.flac")
        self.assertDecodes(self.work / "glued.flac", self.pcm)
        self.assertEqual(len(metadata(one)[0]), 3)
