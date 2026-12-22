from math import sin
import struct
import wave

from check_encode import reference_pcm
from verify import ROOT, call, groove, query


def write_source():
    path = ROOT / "contrasts.wav"
    samples = bytearray()
    for i in range(1537):
        a = round(27000 * sin(0.82 * i))
        b = round(19000 * sin(0.73 * i))
        if i < 256:
            a = b = 0
        elif i < 512:
            a = (i * 9199 % 65535) - 32767
            b = a
        elif i >= 1024:
            b = -a
        samples.extend(struct.pack("<hh", a, b))
    with wave.open(str(path), "wb") as stream:
        stream.setparams((2, 2, 44100, 1537, "NONE", ""))
        stream.writeframes(samples)
    return path, samples


def check_models():
    source, samples = write_source()
    labels = {"independent": 1, "left-side": 8, "side-right": 9, "mid-side": 10}
    sizes = {}
    for mode in [*labels, "auto"]:
        path = ROOT / f"contrasts-{mode}.flac"
        path.unlink(missing_ok=True)
        groove("encode", source, path, "--lpc", "4", "--partitions", "3",
               "--stereo", mode, "--block", "512")
        reference_pcm(path, 16, samples)
        stats = query("stats", path)
        assert stats["samples"] == 1537 and stats["pcm_bits"] == len(samples) * 8
        framing = stats["framing_bits"] + stats["padding_bits"] + stats["metadata_bytes"] * 8
        assert framing + sum(p["bits"] for p in stats["models"]) == path.stat().st_size * 8
        if mode in labels:
            assert stats["modes"][labels[mode]] == 4
        report = ROOT / f"contrasts-{mode}.ana"
        call("flac", "-saf", path, "-o", report)
        lines = [dict(pair.split("=") for pair in line.split()) for line in
                 report.read_text().splitlines() if line.startswith("\tsubframe=")]
        for model in stats["models"]:
            assert model["planes"] == sum(p["type"].lower() == model["kind"] for p in lines)
        assert any(p["type"] == "LPC" for p in lines)
        if mode == "auto":
            assert any(int(p.get("partition_order", 0)) > 0 for p in lines)
        sizes[mode] = path.stat().st_size
    assert sizes["auto"] <= min(sizes.values())
    print("All stereo modes matched libFLAC and FFmpeg. File bytes", sizes)


if __name__ == "__main__":
    check_models()
