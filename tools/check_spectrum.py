import cmath
import json
import math
import struct
import wave

from verify import ROOT, call, groove


def analyze(path, *args):
    return json.loads(groove("spectrum", path, "--json", *args))


def dft(samples, n, k):
    ends = list(range(n, len(samples), n // 2)) + [len(samples)]
    power = []
    for end in ends:
        section = samples[max(0, end - n):end]
        start = (n - len(section)) // 2
        span = range(start, start + len(section))
        window = [0.5 - 0.5 * math.cos(math.tau * j / n) for j in span]
        value = sum(y * w * cmath.exp(-1j * math.tau * k * j / n)
                    for j, y, w in zip(span, section, window))
        gain = 1 if k in (0, n // 2) else 2
        power.append((abs(value) / sum(window) * gain / 32768) ** 2)
    return math.sqrt(sum(power) / len(power))


def check():
    wav = ROOT / "two-tone.wav"
    src = wav.with_suffix(".flac")
    rate = 8000
    data = bytearray()
    mid = []
    for i in range(4390):
        a = round(16384 * math.sin(math.tau * 432.1 * i / rate))
        b = round(8192 * math.cos(math.tau * 1000 * i / rate))
        mid.append(a)
        data.extend(struct.pack("<hh", a+b, a-b))
    with wave.open(str(wav), "wb") as stream:
        stream.setparams((2, 2, rate, len(mid), "NONE", ""))
        stream.writeframes(data)
    call("flac", "-sf", "-b", "576", "-o", src, wav)
    for start, end in [(435, 4056), (0, 4096), (1024, 1106)]:
        args = ("--size", "1024", "--range", str(start), str(end), "--channel", "mid",
                "--reference", "432", "--top", "2")
        a = analyze(wav, *args)
        assert a == analyze(src, *args)
        assert len(a["amplitudes"]) == 513 and a["step"] == rate / 1024
        for k in (0, 1, 53, 54, 55, 56, 57, 128, 411, 512):
            value = dft(mid[start:end], 1024, k)
            assert abs(a["amplitudes"][k] - value) < 1e-10
        if end - start >= 1024:
            peak = a["peaks"][0]
            assert peak["note"]["name"] == "A4" and abs(peak["note"]["cents"]) < 1.0
            assert abs(peak["hz"]-432.1) < 0.2 and abs(peak["db"]+6.02) < 0.25
    side = analyze(src, "--channel", "side", "--size", "512", "--top", "1")
    assert len(side["peaks"]) == 1
    assert abs(side["peaks"][0]["hz"] - 1000) < 0.01
    assert abs(side["peaks"][0]["db"] + 12.0412) < 0.001
    assert b"A4" in groove("spectrum", src, "--channel", "0")
    for args in [("--size", "0"), ("--top", "99"), ("--channel", "2"),
                 ("--json", "--json"), ("--size", "12"), ("--range", "4000", "8000")]:
        groove("spectrum", src, *args, reject=True)
    print("checked direct DFT, calibrated peaks, stereo cancellation, tuning and WAVE/FLAC equality")


if __name__ == "__main__":
    check()
