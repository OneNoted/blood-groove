import json
import random
import struct
import wave
from fractions import Fraction

from check_decode import waveform, as_wave_bytes
from check_encode import reference_pcm
from check_metadata import fresh
from verify import groove, query, ROOT, reference


def reference_montage(edit, pcm, channels, bits):
    width = bits // 8
    stride = width * channels
    output = []
    for clip in edit["cuts"]:
        join = clip.get("join", 0)
        head = clip.get("fade_in", 0)
        tail = clip.get("fade_out", 0)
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
            for ch in range(channels):
                start = source * stride + ch * width
                sample = int.from_bytes(pcm[start:start + width], "little", signed=True) * scale
                if i < join:
                    sample = (sample * (i + 1) + output[offset + i][ch] * (join - i)) / (join + 1)
                frame.append(sample)
            if i < join:
                output[offset + i] = frame
            else:
                output.append(frame)
    result = bytearray()
    for frame in output:
        for value in frame:
            rounded = int(abs(value) + Fraction(1, 2)) * (-1 if value < 0 else 1)
            result += rounded.to_bytes(width, "little", signed=True)
    return bytes(result)


def render(source, edits, raw, channels, bits):
    recipe = ROOT / "cuts.json"
    recipe.write_text(json.dumps(edits))
    output = fresh(f"cuts-{bits}.flac")
    plan = json.loads(groove("montage-plan", source, recipe, "--json"))
    assert plan == json.loads(groove("montage", source, recipe, output, "--json"))
    saved = json.loads(groove("montage-show", output))
    assert saved == plan["edit"]
    expected = reference_montage(edits, raw, channels, bits)
    assert len(expected) == plan["total"] * channels * (bits // 8)
    reference_pcm(output, bits, expected)
    query("verify", output)
    return output


def music():
    wave_path, src, pcm = reference()
    recipe = dict(version=1, title="Night flight", rate=44100, samples=9137,
                  region=dict(start=64, end=9100),
                  cuts=[dict(start=211, end=4561, gain=750, fade_in=65),
                        dict(start=132, end=5117, reverse=True, join=511, fade_out=129),
                        dict(start=5000, end=8999, join=127, gain=875)])
    output = render(src, recipe, pcm, 2, 16)
    tags = query("info", output)["comments"]["fields"]
    assert [t["value"] for t in tags if t["name"] == "ARTIST"] == ["Río", "Glass"]
    replay = fresh("cuts-replay.flac")
    saved = ROOT / "cuts-replay.json"
    saved.write_bytes(groove("montage-show", output))
    groove("montage", wave_path, saved, replay)
    groove("compare", output, replay)
    cut = fresh("cuts-local.flac")
    groove("cut", output, cut, "30", "5350")
    groove("montage-show", cut, reject=True)
    groove("montage", src, saved, output, reject=True)
    before = src.read_bytes()
    target = fresh("cuts-invalid.flac")
    for patch in [dict(rate=8000), dict(samples=9000), dict(title=""),
                  dict(cuts=[]), dict(cuts=[dict(start=80, end=100, join=1)]),
                  dict(cuts=[dict(start=80, end=100, gain=1001)]),
                  dict(cuts=[dict(start=80, end=100, fade_out=21)])]:
        saved.write_text(json.dumps(recipe | patch))
        groove("montage", src, saved, target, reject=True)
        assert not target.exists()
    assert src.read_bytes() == before


def extremes(channels, bits):
    source = ROOT / f"montage-{bits}.wav"
    raw = waveform(channels, bits, 1705, "noise")
    with wave.open(str(source), "wb") as stream:
        stream.setparams((channels, bits // 8, 32000, 1705, "NONE", ""))
        stream.writeframes(as_wave_bytes(raw, bits))
    recipe = dict(version=1, title="Precision", rate=32000, samples=1705,
                  region=dict(start=0, end=1705),
                  cuts=[dict(start=10, end=990, reverse=True, gain=500),
                        dict(start=200, end=1690, join=255, fade_in=129),
                        dict(start=0, end=300, join=300), dict(start=0, end=1)])
    render(source, recipe, raw, channels, bits)


def fractional_dissolves():
    rng = random.Random(8908)
    values = [750, -750, 100, -100, -(2**31), 2**31 - 1]
    values += [rng.randrange(-(2**31), 2**31) for _ in range(506)]
    raw = struct.pack("<512i", *values)
    source = ROOT / "quantization.wav"
    with wave.open(str(source), "wb") as stream:
        stream.setparams((1, 4, 48000, 512, "NONE", ""))
        stream.writeframes(raw)
    cuts = [dict(start=0, end=2, gain=18), dict(start=2, end=4, gain=145)]
    free = 0
    while len(cuts) < 256:
        length = rng.randrange(3, 96)
        join = rng.randint(0, min(free, length))
        head = rng.randint(0, length)
        tail = rng.randint(0, length - head)
        start = rng.randrange(512 - length)
        cuts.append(dict(start=start, end=start + length, join=join,
                         fade_in=head, fade_out=tail, gain=rng.randint(0, 1000),
                         reverse=rng.choice([True, False])))
        free = length - join
    recipe = dict(version=1, title="Half samples", rate=48000, samples=512,
                  region=dict(start=0, end=512), cuts=cuts)
    render(source, recipe, raw, 1, 32)


if __name__ == "__main__":
    fractional_dissolves()
    music()
    for case in [(1, 8), (6, 24), (2, 32)]:
        extremes(*case)
    print("Both external decoders matched exact rational envelopes at 8, 16, 24 and 32 bits. Replayed recovered decisions from WAVE.")
