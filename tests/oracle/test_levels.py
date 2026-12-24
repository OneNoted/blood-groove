import cmath
import math
import struct
from statistics import correlation, mean, pstdev

from reference import REPOSITORY, Case, call, ffmpeg_pcm, groove, query, write_wave

FILTER = [14, -239, -155, -68, 90, 240, 271, 122, -161, -424, -477, -218, 272, 730, 832, 390, -487, -1364, -1641, -838, 1125, 3810, 6388, 7964]


def ebur128(path, extra=""):
    text = call("ffmpeg", "-v", "error", "-i", path, "-af", f"{extra}ebur128=metadata=1:peak=sample,ametadata=mode=print:file=-", "-f", "null", "-")
    rows = []
    for line in text.decode().splitlines():
        if line.startswith("frame:"):
            rows.append({})
        elif line.startswith("lavfi.r128."):
            key, value = line.split("=")
            rows[-1][key.removeprefix("lavfi.r128.")] = float(value)
    return rows


def rms(values):
    return math.sqrt(mean(x * x for x in values))


def db(value):
    return 20 * math.log10(value / 32768)


def fourier(samples, size, bin):
    ends = list(range(size, len(samples), size // 2)) + [len(samples)]
    power = []
    for end in ends:
        part = samples[max(0, end - size):end]
        span = range((size - len(part)) // 2, (size - len(part)) // 2 + len(part))
        window = [0.5 - 0.5 * math.cos(math.tau * j / size) for j in span]
        value = sum(y * w * cmath.exp(-1j * math.tau * bin * j / size) for j, y, w in zip(span, part, window))
        power.append((abs(value) / sum(window) * (1 if bin in (0, size // 2) else 2) / 32768) ** 2)
    return math.sqrt(sum(power) / len(power))


def frequency(values, rate):
    turns = [i - a / (b - a) for i, (a, b) in enumerate(zip(values, values[1:])) if a <= 0 < b]
    return (len(turns) - 1) * rate / (turns[-1] - turns[0])


class Levels(Case):
    def tone(self, name, rate, channels, pattern):
        pcm = bytearray()
        for i in range(len(pattern) * rate // 10):
            for channel, amplitude in enumerate(channels):
                value = pattern[10 * i // rate] * amplitude * math.sin(math.tau * (82 if channel == 3 else 997) * i / rate)
                pcm.extend(struct.pack("<h", round(32767 * value)))
        return write_wave(self.work / f"{name}.wav", pcm, len(channels), 16, rate)

    def test_loudness_agrees_with_ffmpeg(self):
        steps = self.tone("steps", 16000, [0.8, 0.4], [1] * 22 + [0.01] * 27 + [0.27] * 20 + [1] * 20)
        calibration = self.tone("calibration", 48000, [1.0], [1] * 8)
        surround = self.tone("surround", 48000, [0.12, 0.12, 0.08, 0.98, 0.24, 0.3], [1] * 6)
        for path in [steps, calibration, surround]:
            report, rows = query("loudness", path, "--timeline"), ebur128(path)
            for mine, theirs in zip(report["timeline"], rows[3:], strict=True):
                for key, value in [("momentary", theirs["M"]), ("short_term", theirs["S"])]:
                    if value > -70:
                        self.assertClose(mine[key], value, 0.008)
            self.assertClose(report["integrated"]["lufs"], rows[-1]["I"], 0.05)
            self.assertClose(report["sample_peak"] / 32768, rows[-1]["sample_peak"], 0.00055)
        self.assertClose(query("loudness", calibration)["integrated"]["lufs"], -3.01, 0.04)
        self.assertIsNone(query("loudness", self.tone("subwoofer", 48000, [0, 0, 0, 0.98, 0, 0], [1] * 5))["integrated"]["lufs"])
        history = [row["S"] for row in ebur128(steps, "apad=pad_dur=1.5,")[29:] if row["S"] >= -70]
        gate = 10 * math.log10(mean(10 ** (x / 10) for x in history)) - 20
        kept = sorted(x for x in history if x >= gate)
        for share, key in [(0.1, "low"), (0.95, "high")]:
            self.assertClose(query("loudness", steps)["range_lu"][key], kept[math.floor((len(kept) - 1) * share + 0.5)], 0.008)

    def test_peaks_between_samples_follow_the_published_filter(self):
        pcm = bytearray()
        for i in range(9600):
            volume = min(1.0, i / 200, (9599 - i) / 200)
            pcm.extend(struct.pack("<hh", round(28000 * volume) * (1 if i % 4 < 2 else -1), round(7000 * volume * math.cos(math.tau * i * 340 / 16000))))
        source = write_wave(self.work / "between.wav", pcm, rate=16000)
        found = query("headroom", source, "--range", 305, 8155, "--ceiling", "0")
        taps = FILTER + FILTER[::-1]
        for channel, plane in enumerate(found["planes"]):
            samples = [pair[channel] for pair in struct.iter_unpack("<hh", pcm)][305:8155]
            result = [0] * (4 * len(samples) + 44)
            for i, sample in enumerate(samples):
                for j, tap in enumerate(taps):
                    result[4 * i + j] += tap * sample
            sizes = list(map(abs, result))
            self.assertClose(plane["interpolated_db"], 20 * math.log10(max(sizes) / (8192 * 32768)), 1e-8)
            self.assertEqual(plane["at_eighth"], 305 * 8 + 2 * sizes.index(max(sizes)) - 47)
        for target, limited in [("-18", False), ("-1", True)]:
            path = self.work / f"to{target}.flac"
            plan = query("normalize", source, "--target", target, "--ceiling", "-2")
            report = query("normalize", source, "--target", target, "--ceiling", "-2", "-o", path)
            self.assertEqual([report["gain"]["limited"], report["gain"]], [limited, plan["gain"]])
            multiplier = report["gain"]["multiplier"]
            scaled = [math.copysign(math.floor(abs(v) * multiplier + 0.5), v) for v, in struct.iter_unpack("<h", pcm)]
            self.assertDecodes(path, b"".join(struct.pack("<h", int(v)) for v in scaled))
            self.assertClose(report["after"]["levels"]["integrated"]["lufs"], ebur128(path)[-1]["I"], 0.06)

    def test_levels_and_columns_agree_with_plain_statistics(self):
        frames = [[int(17000 * math.sin(0.113 * i)) + 6000, int(-8500 * math.sin(0.113 * i)) - 1500] for i in range(9137)]
        source = write_wave(self.work / "levels.wav", b"".join(struct.pack("<hh", *f) for f in frames))
        start, end = 1017, 8411
        report = query("measure", source, "--columns", "53", "--range", start, end)
        left, right = zip(*frames[start:end])
        for found, values, columns in zip(report["channels"], (left, right), report["waveform"]):
            for key, value in [("rms", rms(values)), ("rms_db", db(rms(values))), ("dc", mean(values)), ("ac_rms", pstdev(values)),
                               ("peak_db", db(max(map(abs, values)))), ("crest_db", 20 * math.log10(max(map(abs, values)) / rms(values)))]:
                self.assertAlmostEqual(found[key], value, 7, key)
            for i, column in enumerate(columns):
                part = values[len(values) * i // 53:len(values) * (i + 1) // 53]
                self.assertEqual([column["minimum"], column["maximum"]], [min(part), max(part)])
                self.assertAlmostEqual(column["rms"], rms(part), 7)
        self.assertAlmostEqual(report["stereo"]["correlation"], correlation(left, right), 9)
        self.assertAlmostEqual(report["stereo"]["side_db"], db(rms([(a - b) / 2 for a, b in zip(left, right)])), 9)

    def test_the_spectrum_equals_a_direct_transform(self):
        mid = [round(16384 * math.sin(math.tau * 432.1 * i / 8000)) for i in range(4390)]
        side = [round(8192 * math.cos(math.tau * 1000 * i / 8000)) for i in range(4390)]
        source = write_wave(self.work / "tones.wav", b"".join(struct.pack("<hh", a + b, a - b) for a, b in zip(mid, side)), rate=8000)
        for start, end in [(435, 4056), (0, 4096), (1024, 1106)]:
            found = query("spectrum", source, "--size", "1024", "--range", start, end, "--channel", "mid", "--reference", "432")
            for bin in (0, 1, 54, 55, 56, 128, 411, 512):
                self.assertClose(found["amplitudes"][bin], fourier(mid[start:end], 1024, bin), 1e-10)
        peak = query("spectrum", source, "--channel", "side", "--size", "512", "--top", "1")["peaks"][0]
        self.assertClose(peak["hz"], 1000, 0.01)
        self.assertClose(peak["db"], -12.0412, 0.001)

    def test_a_practice_duet_plays_the_written_pitches(self):
        score, path = REPOSITORY / "examples" / "foxglove.duet", self.work / "foxglove.wav"
        chart = query("duet", score)
        groove("duet", score, "-o", path)
        left, right = zip(*struct.iter_unpack("<hh", ffmpeg_pcm(path, "s16le")))
        ticks = [0, 36, 48, 72, 108, 120, 144, 168, 192, 216, 252, 264, 288, 312, 336, 360]
        pitches = [62, 65, 69, 72, 71, 67, 64, 65, 62, 69, 67, 64, 65, 69, 72, 74]
        last = 0
        for note, tick, midi in zip(chart["notes"], ticks, pitches, strict=True):
            target, start, end = 440 * 2 ** ((midi - 69) / 12), note["start"], note["end"]
            self.assertEqual(start, round(tick * 16000 * 60 / (108 * 24)))
            self.assertFalse(any(left[last:start]) or any(right[last:start]))
            self.assertClose(frequency(left[start + 480:end - 640], 16000), target, 0.05)
            if not note["vibrato"]:
                self.assertClose(1200 * math.log2(frequency(right[start + 480:end - 640], 16000) / target), note["cents"], 1)
            last = end
        report = query("coach", score, path)
        self.assertEqual([r["target"]["line"] for r in report["results"] if r["verdict"] != "centered"], [5, 7, 14, 24, 28])
