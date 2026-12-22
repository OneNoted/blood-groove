import json
import struct
import subprocess
import wave

from check_encode import reference_pcm
from verify import ROOT, groove, query, reference


def compare(left, right, expected):
    result = subprocess.run(["transfusion", "run", "--", "compare", left, right, "--json"],
                            capture_output=True)
    assert result.returncode == expected, (result.stderr, result.stdout)
    return json.loads(result.stdout)


def output(stem):
    path = ROOT / f"{stem}.flac"
    path.unlink(missing_ok=True)
    return path


def test_sparse_wave():
    wav, _, samples = reference()
    source = ROOT / "sparse-input.wav"
    header = bytearray(wav.read_bytes()[:44])
    skip = 320 * 1024 * 1024
    struct.pack_into("<I", header, 4, skip + len(samples) + 36)
    struct.pack_into("<I", header, 40, skip + len(samples))
    try:
        with source.open("wb") as stream:
            stream.write(header)
            stream.seek(len(header) + skip)
            stream.write(samples)
        assert query("info", source)["total"] == skip // 4 + 9137
        dest = output("sparse-window")
        groove("encode", source, dest, "--range", str(skip // 4), "end", "--block", "777")
        reference_pcm(dest, 16, samples)
        assert compare(dest, wav, 0)["equal"]
        print("Read an exact excerpt after 320 MiB of sparse PCM without loading the complete file.")
    finally:
        source.unlink(missing_ok=True)


def test_mixed():
    wav, flac, samples = reference()
    dest = output("interleave")
    groove("assemble", dest, wav, "0", "7", flac, "7", "4096", wav, "4096", "end")
    assert compare(wav, dest, 0)["equal"] and compare(flac, dest, 0)["equal"]
    reference_pcm(dest, 16, samples)
    clip = output("trimmed-wave")
    groove("cut", wav, clip, "0", "8188")
    r = compare(flac, clip, 1)
    assert r["changed"] == 0 and r["first"] == 8188 and r["unpaired"] == 949
    print("Combined WAVE and FLAC across tiny and full frames. Length-only differences reported exactly.")


def test_differences():
    _, src, samples = reference()
    changed = ROOT / "changed.wav"
    values = bytearray(samples)
    for position, channel, delta in [(1023, 1, -3), (1024, 0, 29), (1024, 1, 47), (9111, 0, -17)]:
        at = position * 4 + channel * 2
        value = struct.unpack_from("<h", samples, at)[0]
        struct.pack_into("<h", values, at, value + delta)
    with wave.open(str(changed), "wb") as stream:
        stream.setparams((2, 2, 44100, len(samples) // 4, "NONE", ""))
        stream.writeframes(values)
    result = compare(src, changed, 1)
    assert result["changed"] == 3 and result["compared"] == 9137
    assert (result["first"], result["channel"]) == (1023, 1)
    assert result["left_value"] - result["right_value"] == 3
    assert result["channels"] == [{"changed": 2, "peak": 29}, {"changed": 2, "peak": 47}]
    print("Detected all four modified values at three positions including a frame boundary.")


if __name__ == "__main__":
    test_sparse_wave()
    test_mixed()
    test_differences()
