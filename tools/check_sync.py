import json
import random
import statistics
import struct
import wave

from check_encode import reference_pcm
from check_metadata import fresh
from verify import ROOT, call, groove, query, reference


def recording(name, bits, channels, raw):
    path = ROOT / (name + ".wav")
    with wave.open(str(path), "wb") as stream:
        stream.setparams((channels, bits // 8, 32000, 0, "NONE", ""))
        stream.writeframes(raw)
    return path


def as24(value):
    return value.to_bytes(3, "little", signed=True)


def mono24(name, values, block):
    wav = recording(name, 24, 1, b"".join(as24(x) for x in values))
    path = wav.with_suffix(".flac")
    call("flac", "-sf", "-b", str(block), "-o", path, wav)
    return path


def delayed_pair():
    rng = random.Random(4809)
    guide = [rng.randrange(-32768, 32768) for _ in range(16534)]
    guide[15768:15770] = [-32768, 32767]
    source = recording("sync-left", 16, 2, b"".join(struct.pack("<hh", 5, x) for x in guide))
    shifted = [0] * 37 + [-x * 127 + 990 + rng.randrange(-6666, 6667) for x in guide]
    source_flac = source.with_suffix(".flac")
    call("flac", "-sf", "-b", "1024", "-o", source_flac, source)
    take = mono24("sync-right", shifted, 576)
    opts = ["--checks", "4", "--pair", "1", "0", "--search", "64", "--json"]
    report = json.loads(groove("align", source_flac, take, *opts))
    assert report["shift"] == 37 and report["status"] == "distinct"
    assert report["samples"] == len(guide) and report["survey"]["change_ppm"] == 0
    for row in report["survey"]["readings"]:
        start, end = row["window"]["start"], row["window"]["end"]
        a = guide[start + 64:end - 64]
        match = statistics.correlation(a, shifted[start + 101:end - 27])
        assert abs(row["timing"]["best"]["correlation"] - match) < 1e-10
    for left in [source, source_flac]:
        paired = fresh("sync-master.flac")
        assert json.loads(groove("stereo", left, take, paired, *opts)) == report
        expected = b"".join(as24(x << 8) + as24(y) for x, y in zip(guide, shifted[37:], strict=True))
        reference_pcm(paired, 24, expected)
        query("verify", paired)
        groove("stereo", left, take, paired, *opts, reject=True)
    solo = fresh("sync-excerpt.flac")
    groove("solo", source_flac, solo, "1", "113", "16439")
    reference_pcm(solo, 16, b"".join(struct.pack("<h", x) for x in guide[113:16439]))
    backwards = json.loads(groove("align", take, source, "--pair", "0", "1", "--json"))
    assert backwards["shift"] == -37 and backwards["reference"]["start"] == 37
    for split, expected_status in [(8266, "moving"), (9000, "weak")]:
        moving = mono24("sync-drift", shifted[:split] + [0, 0] + shifted[split:], 1152)
        wrong = json.loads(groove("align", source, moving, *opts))
        assert wrong["status"] == expected_status and wrong["survey"]["spread"] == 2
        rejected = fresh("out-of-sync.flac")
        groove("stereo", source, moving, rejected, *opts, reject=True)
        assert not rejected.exists()
    print("Signed alignment and four direct correlations matched. Both decoders preserved mixed precision and polarity. A two-sample slip blocked export.")


def exact_reassembly():
    wav, flac, raw = reference()
    left, right, rebuilt = [fresh("pair-" + name + ".flac") for name in ("left", "right", "mix")]
    groove("solo", wav, left, "0")
    groove("solo", flac, right, "1")
    report = json.loads(groove("align", left, left, "--json"))
    assert report["status"] == "ambiguous"
    groove("stereo", left, left, rebuilt, reject=True)
    assert not rebuilt.exists()
    groove("stereo", left, right, rebuilt, "--shift", "0")
    reference_pcm(rebuilt, 16, raw)
    groove("compare", wav, rebuilt)
    print("Resolved periodic ambiguity with a manual shift. Exact split and reassembly matched the stereo source.")


if __name__ == "__main__":
    delayed_pair()
    exact_reassembly()
