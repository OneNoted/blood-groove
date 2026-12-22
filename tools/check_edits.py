import json
import wave

from check_encode import reference_pcm
from verify import ROOT, call, groove, query, reference


def payloads(path):
    analysis = path.with_suffix(".ana")
    call("flac", "-saf", path, "-o", analysis)
    contents = path.read_bytes()
    result = []
    for line in analysis.read_text().splitlines():
        if not line.startswith("frame="):
            continue
        fields = dict(pair.split("=") for pair in line.split())
        offset = int(fields["offset"])
        end = offset + int(fields["bits"]) // 8
        frame = contents[offset:end]
        width = 8 - (frame[4] ^ 255).bit_length()
        at = 4 + max(width, 1)
        at += {6: 1, 7: 2}.get(frame[2] >> 4, 0)
        at += {12: 1, 13: 2, 14: 2}.get(frame[2] & 15, 0)
        result.append(frame[at + 1:-2])
    return result


def new(name):
    target = ROOT / f"edit-{name}.flac"
    target.unlink(missing_ok=True)
    return target


def check_reuse():
    _, src, samples = reference()
    old = payloads(src)
    cut = new("aligned")
    message = groove("cut", src, cut, "1024", "8192")
    assert b"7 payloads reused" in message and b"0 blocks rebuilt" in message
    assert payloads(cut) == old[1:8]
    reference_pcm(cut, 16, samples[1024 * 4:8192 * 4])
    tail = new("edge")
    groove("cut", src, tail, "1020", "7311")
    assert payloads(tail)[1:-1] == old[2:7]
    reference_pcm(tail, 16, samples[1020 * 4:7311 * 4])
    assert call("metaflac", "--show-tag=ARTIST", tail) == call("metaflac", "--show-tag=ARTIST", src)
    one = new("one")
    groove("cut", src, one, "9136", "end")
    reference_pcm(one, 16, samples[-4:])
    print("Reused seven intact packets and five internal payloads byte for byte. Verified a single-sample tail.")


def check_order():
    _, src, samples = reference()
    assembled = new("sequence")
    selections = [src, "0:00.005", "0:00.1", src, "9136", "end", src, "0", "2", src, "4000", "end"]
    plan = json.loads(groove("plan", "--json", *selections))
    assert [part["output"] for part in plan["items"]] == [0, 4189, 4190, 4192]
    expected = samples[221 * 4:4410 * 4] + samples[-4:] + samples[:8] + samples[4000 * 4:]
    groove("assemble", assembled, *selections)
    assert plan["samples"] == len(expected) // 4
    reference_pcm(assembled, 16, expected)
    nested = new("nested")
    groove("assemble", nested, assembled, "300", "6000", src, "4096", "end")
    reference_pcm(nested, 16, expected[1200:24000] + samples[4096 * 4:])
    rows = query("frames", nested)
    assert all(row["variable"] for row in rows) and min(row["count"] for row in rows[:-1]) >= 16
    print("Reassembled clock ranges, two adjacent tiny edges and an edited source. Matched both external decoders.")


def check_failures():
    _, src, samples = reference()
    other = new("other-rate")
    pcm = other.with_suffix(".wav")
    with wave.open(str(pcm), "wb") as stream:
        stream.setparams((2, 2, 48000, 50, "NONE", ""))
        stream.writeframes(samples[:200])
    call("flac", "-fs", "-o", other, pcm)
    output = new("invalid")
    groove("assemble", output, src, "0", "100", other, "0", "end", reject=True)
    groove("cut", src, output, "0", "9999", reject=True)
    broken = new("corrupt")
    damaged = bytearray(src.read_bytes())
    damaged[-5] ^= 128
    broken.write_bytes(damaged)
    groove("assemble", output, src, "1", "2000", broken, "1000", "end", reject=True)
    assert not list(ROOT.glob(output.name + "*"))
    print("Format mismatch, out-of-bounds selection and corrupt late source left no partial output.")


if __name__ == "__main__":
    check_reuse()
    check_order()
    check_failures()
