import struct
import wave

from check_decode import as_wave_bytes, waveform
from verify import ROOT, call, groove, query, reference


def reference_pcm(encoded, bits, samples):
    raw = call("flac", "-dsc", "--force-raw-format", "--endian=little", "--sign=signed", encoded)
    assert raw == samples, (encoded, len(samples), len(raw))
    format_name = f"s{bits}le" if bits > 8 else "s8"
    audio = call("ffmpeg", "-v", "error", "-i", encoded, "-f", format_name, "-")
    assert audio == samples, (encoded, bits, len(samples), len(audio))


def test_encoding(channels, bits, kind, rate, count, block):
    stem = ROOT / f"encoded-{channels}-{bits}-{kind}"
    pcm = stem.with_suffix(".wav")
    encoded = stem.with_suffix(".flac")
    encoded.unlink(missing_ok=True)
    samples = waveform(channels, bits, count, kind)
    with wave.open(str(pcm), "wb") as stream:
        stream.setparams((channels, bits // 8, rate, count, "NONE", ""))
        stream.writeframes(as_wave_bytes(samples, bits))
    groove("encode", pcm, encoded, "--block", str(block), "--seek", str(block + 10))
    call("flac", "-ts", encoded)
    reference_pcm(encoded, bits, samples)
    rows = query("frames", encoded)
    assert len(rows) == (count + block - 1) // block
    assert sum(row["count"] for row in rows) == count
    meta = query("info", encoded)
    assert meta["info"]["min_frame"] == min(row["length"] for row in rows)
    assert meta["info"]["max_frame"] == max(row["length"] for row in rows)


def test_music():
    pcm, _, samples = reference()
    encoded = ROOT / "echo.flac"
    direct = ROOT / "direct.flac"
    for path in [encoded, direct]:
        path.unlink(missing_ok=True)
    groove("encode", pcm, encoded, "--block", "1024", "--seek", "1500",
           "--tag", "ARTIST=Béla", "--tag", "ARTIST=Tala", "--tag", "TITLE=Echo")
    groove("encode", pcm, direct, "--direct", "--seek", "0")
    assert encoded.stat().st_size < direct.stat().st_size // 2
    assert not query("info", direct)["seek"]["points"]
    assert call("metaflac", "--show-tag=ARTIST", encoded).decode().splitlines() == ["ARTIST=Béla", "ARTIST=Tala"]
    assert call("metaflac", "--show-total-samples", encoded).strip() == b"9137"
    reference_pcm(encoded, 16, samples)
    reference_pcm(direct, 16, samples)
    excerpt = call("flac", "-dsc", "--force-raw-format", "--endian=little", "--sign=signed",
                   "--skip=3135", "--until=8871", encoded)
    assert excerpt == samples[3135 * 4:8871 * 4]
    print(f"Echo rendered to {encoded.stat().st_size} bytes, direct to {direct.stat().st_size}. Matched tags and seeked PCM.")


def test_valid_bits():
    source = ROOT / "packed-20.wav"
    encoded = source.with_suffix(".flac")
    encoded.unlink(missing_ok=True)
    samples = b"".join((i << 4).to_bytes(3, "little", signed=True)
                       for i in [-524288, 524287, 1, -1, 0] * 33)
    fmt = struct.pack("<HHIIHHHHI", 65534, 1, 44100, 132300, 3, 24, 22, 20, 4)
    fmt += bytes.fromhex("0100000000001000800000aa00389b71")
    source.write_bytes(b"RIFF" + struct.pack("<I", 61 + len(samples)) +
                       b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt +
                       b"data" + struct.pack("<I", len(samples)) + samples + b"\x00")
    groove("encode", source, encoded)
    assert call("metaflac", "--show-bps", encoded).strip() == b"20"
    assert call("ffmpeg", "-v", "error", "-i", encoded, "-f", "s24le", "-") == samples


if __name__ == "__main__":
    test_music()
    for case in [
        (1, 8, "silence", 8000, 1, 16),
        (1, 8, "noise", 12345, 903, 192),
        (1, 16, "ramp", 44100, 1153, 576),
        (2, 24, "wasted", 96000, 1763, 512),
        (2, 32, "noise", 48000, 533, 128),
        (2, 32, "correlated", 192000, 1313, 401),
        (6, 24, "ramp", 48000, 751, 256),
        (8, 16, "noise", 44100, 473, 64),
    ]:
        test_encoding(*case)
    test_valid_bits()
    print("Both external decoders matched eight PCM sources. FFmpeg also restored packed 20-bit samples.")
