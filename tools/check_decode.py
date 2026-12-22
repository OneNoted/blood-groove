from random import Random
import struct
import wave

from verify import ROOT, call, groove, query, reference


def waveform(channel_count, bits, total, kind):
    rng = Random(50137)
    result = bytearray()
    maximum = (1 << (bits - 1)) - 1
    for i in range(total):
        a = rng.randrange(-maximum - 1, maximum + 1)
        for channel in range(channel_count):
            value = rng.randrange(-maximum - 1, maximum + 1)
            if kind == "silence":
                value = 0
            elif kind == "ramp":
                value = ((i * 13 + channel) & 127) - 64
            elif kind == "correlated":
                value = (a >> 1) + channel
            elif kind == "wasted":
                value &= ~15
            if i == 0 and kind == "noise":
                value = -maximum - 1 if channel == 0 else maximum
            result.extend(value.to_bytes(bits // 8, "little", signed=True))
    return result


def data_chunk(path):
    data = path.read_bytes()
    assert data.startswith(b"RIFF") and data[8:12] == b"WAVE"
    assert struct.unpack_from("<I", data, 4)[0] == len(data) - 8
    at = 12
    while at < len(data):
        name, size = struct.unpack_from("<4sI", data, at)
        at += 8
        if name == b"data":
            return data[at:at + size]
        at += size + (size & 1)
    raise AssertionError("missing PCM")


def as_wave_bytes(samples, bits):
    if bits == 8:
        return bytes(b ^ 128 for b in samples)
    return bytes(samples)


def test_matrix():
    seen = set()
    for channels, bits, rate, count, kind, preset in [
        (1, 8, 8000, 1, "silence", 0),
        (1, 8, 12345, 903, "noise", 5),
        (1, 16, 48000, 1031, "ramp", 0),
        (2, 24, 96000, 599, "wasted", 8),
        (2, 32, 192000, 724, "correlated", 7),
        (2, 32, 44100, 513, "noise", 5),
        (3, 16, 32000, 513, "silence", 2),
        (6, 24, 48000, 1137, "ramp", 6),
        (8, 16, 44100, 713, "noise", 4),
    ]:
        stem = ROOT / f"{channels}ch-{bits}bit-{kind}"
        source = stem.with_suffix(".flac")
        raw = stem.with_suffix(".raw")
        decoded = stem.with_suffix(".wav")
        decoded.unlink(missing_ok=True)
        samples = waveform(channels, bits, count, kind)
        raw.write_bytes(samples)
        call("flac", "-fs", f"-{preset}", "--force-raw-format", "--endian=little",
             "--sign=signed", f"--channels={channels}", f"--bps={bits}",
             f"--sample-rate={rate}", "-b", "256", "-o", source, raw)
        groove("decode", source, decoded)
        assert data_chunk(decoded) == as_wave_bytes(samples, bits), stem
        info = query("info", decoded)
        assert (info["total"], info["bits"], info["channels"], info["rate"]) == (count, bits, channels, rate)
        for frame in query("inspect", source):
            for plane in frame["coding"]:
                seen.add(plane["kind"])
                if plane["wasted"]:
                    seen.add("wasted")
    assert {"constant", "verbatim", "fixed", "wasted"} <= seen, seen
    print("Decoded nine reference streams across 8/16/24/32-bit depths and one to eight channels.")


def test_glass():
    _, src, samples = reference()
    result = ROOT / "glass-excerpt.wav"
    result.unlink(missing_ok=True)
    groove("decode", src, result, "1019", "5367")
    with wave.open(str(result), "rb") as wav:
        assert wav.readframes(5000) == samples[1019 * 4:5367 * 4]
    before = result.read_bytes()
    groove("decode", src, result, reject=True)
    assert before == result.read_bytes()
    details = query("inspect", src)
    report = ROOT / "decoded.ana"
    call("flac", "-saf", src, "-o", report)
    rows = [dict(pair.split("=") for pair in line.split()) for line in
            report.read_text().splitlines() if line.startswith("\tsubframe=")]
    planes = [c for packet in details for c in packet["coding"]]
    assert len(planes) == len(rows) and "lpc" in {p["kind"] for p in planes}
    for actual, expected in zip(planes, rows):
        assert actual["kind"] == expected["type"].lower()
        assert actual["order"] == int(expected.get("order", 0))
        assert actual["partition_order"] == int(expected.get("partition_order", 0))
        assert actual["precision"] == int(expected.get("qlp_coeff_precision", 0))
    print("Matched the cross-frame excerpt, existing output and reference subframe analysis.")


if __name__ == "__main__":
    test_glass()
    test_matrix()
