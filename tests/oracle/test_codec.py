import hashlib
import struct
from random import Random

from reference import RATE, TOTAL, Case, assemble, call, ffmpeg_pcm, groove, metadata, noise, query, raw_pcm, write_wave


def analysis(path):
    report = path.with_suffix(".ana")
    call("flac", "-saf", path, "-o", report)
    rows = [dict(pair.split("=", 1) for pair in line.split()) for line in report.read_text().splitlines() if "=" in line.split(" ")[0]]
    return [r for r in rows if "frame" in r], [r for r in rows if "subframe" in r]


class Codec(Case):
    def test_streams_of_the_reference_encoder_decode_exactly(self):
        for i, (channels, bits, rate, count, kind, preset) in enumerate([
            (1, 8, 8000, 1, "silence", 0), (1, 8, 12345, 903, "noise", 5), (1, 16, 48000, 1031, "ramp", 0),
            (2, 24, 96000, 599, "wasted", 8), (2, 32, 192000, 724, "correlated", 7), (2, 32, 44100, 513, "noise", 5),
            (3, 16, 32000, 513, "silence", 2), (6, 24, 48000, 1137, "ramp", 6), (8, 16, 44100, 713, "noise", 4),
        ]):
            with self.subTest(channels=channels, bits=bits, kind=kind):
                samples = noise(channels, bits, count, kind)
                raw, source, target = [self.work / f"{i}.{end}" for end in ("raw", "flac", "wav")]
                raw.write_bytes(samples)
                call("flac", "-fs", f"-{preset}", "--force-raw-format", "--endian=little", "--sign=signed", f"--channels={channels}",
                     f"--bps={bits}", f"--sample-rate={rate}", "-b", "256", "-o", source, raw)
                groove("decode", source, target)
                self.assertEqual(ffmpeg_pcm(target, "s8" if bits == 8 else f"s{bits}le"), samples)
                found = query("info", target)
                self.assertEqual([found[k] for k in ("samples", "bits", "channels", "rate")], [count, bits, channels, rate])

    def test_encoded_files_decode_exactly_in_flac_and_ffmpeg(self):
        for i, (channels, bits, kind, rate, count, block) in enumerate([
            (1, 8, "silence", 8000, 1, 16), (1, 8, "noise", 12345, 903, 192), (1, 16, "ramp", 44100, 1153, 576),
            (2, 24, "wasted", 96000, 1763, 512), (2, 32, "noise", 48000, 533, 128), (2, 32, "correlated", 192000, 1313, 401),
            (6, 24, "ramp", 48000, 751, 256), (8, 16, "noise", 44100, 473, 64),
        ]):
            with self.subTest(channels=channels, bits=bits, kind=kind):
                samples = noise(channels, bits, count, kind)
                source = write_wave(self.work / f"{i}.wav", samples, channels, bits, rate)
                target = self.work / f"{i}.flac"
                groove("encode", source, target, "--block", block, "--seek", block + 10)
                self.assertDecodes(target, samples, bits)
                rows, found = query("frames", target), query("info", target)
                self.assertEqual(len(rows), (count + block - 1) // block)
                self.assertEqual([found["min_frame"], found["max_frame"]], [f(r["size"] for r in rows) for f in (min, max)])
                self.assertEqual(found["md5"], hashlib.md5(samples).hexdigest())

    def test_twenty_bit_samples_keep_their_depth(self):
        samples = b"".join((i << 4).to_bytes(3, "little", signed=True) for i in [-524288, 524287, 1, -1, 0] * 33)
        form = struct.pack("<HHIIHHHHI", 65534, 1, RATE, 132300, 3, 24, 22, 20, 4) + bytes.fromhex("0100000000001000800000aa00389b71")
        chunks = b"WAVEfmt " + struct.pack("<I", len(form)) + form + b"data" + struct.pack("<I", len(samples)) + samples + b"\0"
        source, target = self.work / "packed.wav", self.work / "packed.flac"
        source.write_bytes(b"RIFF" + struct.pack("<I", len(chunks)) + chunks)
        groove("encode", source, target)
        self.assertEqual(call("metaflac", "--show-bps", target).strip(), b"20")
        self.assertEqual(ffmpeg_pcm(target, "s24le"), samples)

    def test_every_stereo_coding_matches_the_analysis_of_the_reference(self):
        sizes = {}
        for mode in ["independent", "left-side", "side-right", "mid-side", "auto"]:
            path = self.work / f"{mode}.flac"
            groove("encode", self.wav, path, "--stereo", mode, "--block", "512")
            self.assertDecodes(path, self.pcm)
            stats = query("stats", path)
            parts = stats["metadata_bytes"] * 8 + stats["framing_bits"] + stats["padding_bits"] + sum(m["bits"] for m in stats["models"])
            self.assertEqual(parts, path.stat().st_size * 8)
            planes = analysis(path)[1]
            names = {"linear": "LPC", "fixed": "FIXED", "constant": "CONSTANT", "verbatim": "VERBATIM"}
            for model in stats["models"]:
                self.assertEqual(model["planes"], sum(p["type"] == names[model["model"]] for p in planes))
            sizes[mode] = path.stat().st_size
        self.assertEqual(sizes["auto"], min(sizes.values()))
        direct = self.work / "direct.flac"
        groove("encode", self.wav, direct, "--direct", "--seek", "0")
        self.assertDecodes(direct, self.pcm)
        self.assertLess(sizes["auto"], direct.stat().st_size // 2)

    def test_frames_models_and_seek_points_match_the_reference(self):
        frames, planes = analysis(self.flac)
        found = query("frames", self.flac, "--models")
        layouts = {"INDEPENDENT": "independent", "LEFT_SIDE": "left-side", "RIGHT_SIDE": "side-right", "MID_SIDE": "mid-side"}
        for mine, theirs in zip(found, frames, strict=True):
            self.assertEqual([mine["at"], mine["count"], mine["size"] * 8, mine["layout"]],
                             [int(theirs["offset"]), int(theirs["blocksize"]), int(theirs["bits"]), layouts[theirs["channel_assignment"]]])
        for mine, theirs in zip([c for f in found for c in f["coding"]], planes, strict=True):
            self.assertEqual(mine["model"].replace("linear", "lpc"), theirs["type"].lower())
            self.assertEqual(mine["order"], int(theirs.get("order", 0)))
            self.assertEqual(mine["precision"], int(theirs.get("qlp_coeff_precision", 0)))
            self.assertEqual(max(mine["partitions"], 1), 1 << int(theirs.get("partition_order", 0)))
        info = query("info", self.flac)
        self.assertEqual(info["md5"], call("metaflac", "--show-md5sum", self.flac).decode().strip())
        self.assertEqual([p["sample"] for p in info["seek_points"]], [0, 6144])
        self.assertEqual(info["seek_points"][1]["offset"], found[6]["at"] - info["audio"])

    def test_a_new_seek_table_leaves_the_audio_alone(self):
        dense, bare = self.work / "dense.flac", self.work / "bare.flac"
        groove("reindex", self.flac, dense, "--seek", "1")
        groove("reindex", dense, bare, "--seek", "0")
        for path, points, steps in [(dense, 9, 1), (bare, 0, 9)]:
            self.assertEqual(len(query("info", path)["seek_points"]), points)
            self.assertEqual(metadata(path)[1], metadata(self.flac)[1])
            self.assertDecodes(path, self.pcm)
            self.assertEqual(query("locate", path, 8355)["frames_read"], steps)
            excerpt = self.work / f"{points}.wav"
            groove("decode", path, excerpt, "--range", 6221, "end")
            self.assertEqual(ffmpeg_pcm(excerpt, "s16le"), self.pcm[6221 * 4:])

    def test_large_blocks_and_an_unknown_length(self):
        samples = Random(53).randbytes(4 * 51271)
        wav, source = write_wave(self.work / "wide.wav", samples), self.work / "wide.flac"
        call("flac", "-fs", "-0", "--lax", "--no-seektable", "-b", "24576", "-o", source, wav)
        report = query("verify", source)
        self.assertEqual([report["frames"], report["samples"], report["digest"]], [3, 51271, "matches"])
        data = bytearray(source.read_bytes())
        data[21] &= 240
        data[22:26] = bytes(4)
        source.write_bytes(data)
        target = self.work / "whole.wav"
        groove("decode", source, target)
        self.assertEqual(ffmpeg_pcm(target, "s16le"), samples)

    def test_damage_is_refused_and_leaves_no_file(self):
        target = self.work / "none.wav"
        blocks, audio = metadata(self.flac)
        wrong = [(kind, body if kind != 3 else body[:-1] + bytes([body[-1] ^ 1])) for kind, body in blocks]
        bad = self.work / "bad.flac"
        for data in [self.damaged(self.flac, "crc.flac", [4]).read_bytes(), self.flac.read_bytes()[:-1], assemble(wrong, audio)]:
            bad.write_bytes(data)
            groove("verify", bad, code=2)
        groove("decode", self.damaged(self.flac, "crc.flac", [4]), target, code=2)
        self.assertEqual(list(self.work.glob("none*")), [])
        groove("decode", self.flac, target)
        before = target.read_bytes()
        groove("decode", self.flac, target, code=2)
        self.assertEqual(target.read_bytes(), before)
        self.assertEqual(raw_pcm(self.flac), self.pcm)
        self.assertEqual(len(self.pcm), TOTAL * 4)
