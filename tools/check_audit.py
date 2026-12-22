import hashlib
import json
import random
import wave

from check_metadata import assemble, parts
from verify import ROOT, call, groove, query


def fixture(stem, total, block):
    wav = ROOT / f"{stem}.wav"
    src = wav.with_suffix(".flac")
    pcm = random.Random(7999).randbytes(4*total)
    with wave.open(str(wav), "wb") as stream:
        stream.setparams((2, 2, 48000, total, "NONE", ""))
        stream.writeframes(pcm)
    call("flac", "-0", "-sf", "--lax", "-b", str(block), "-S", "0", "-S", str(block*2), "-o", src, wav)
    ana = src.with_suffix(".ana")
    call("flac", "-saf", src, "-o", ana)
    rows = [dict(pair.split("=") for pair in line.split()) for line in
            ana.read_text().splitlines() if line.startswith("frame=")]
    return src, rows, pcm


def check():
    src, rows, pcm = fixture("oversized", 50855, 16384)
    report = query("verify", src)
    assert report["frames"] == len(rows) == 4 and report["samples"] == len(pcm)//4
    assert report["shortest_block"] == 1703 and report["longest_frame"] > 65536
    assert report["md5"] == hashlib.md5(pcm).hexdigest() and not report["md5_checked"]
    assert report["seek_points"] == 2 and not report["variable"]
    stats = query("stats", src)
    bits = stats["metadata_bytes"] * 8 + stats["framing_bits"] + stats["padding_bits"]
    assert bits + sum(model["bits"] for model in stats["models"]) == src.stat().st_size*8
    for cmd in ["frames", "inspect"]:
        output = json.loads(groove(cmd, src, "--json", "--range", "32768", "50000"))
        selected = output if cmd == "frames" else [entry["packet"] for entry in output]
        assert [p["offset"] for p in selected] == [int(row["offset"]) for row in rows[2:]]
        assert [p["start"] for p in selected] == [32768, 49152]
        groove(cmd, src, "--range", "50855", "end", reject=True)
    data, audio = parts(src)
    damaged = ROOT / "out-of-sync.flac"
    padded = [(kind, body if kind != 1 else b"x"+body[1:]) for kind, body in data]
    damaged.write_bytes(assemble(padded, audio))
    groove("verify", damaged, reject=True)
    wrong = [(kind, body if kind != 3 else body[:-1]+bytes([body[-1]^1])) for kind, body in data]
    damaged.write_bytes(assemble(wrong, audio))
    groove("verify", damaged, reject=True)
    groove("stats", damaged, reject=True)
    damaged.write_bytes(src.read_bytes()[:-1])
    groove("verify", damaged, reject=True)
    tiny, rows, _ = fixture("many-blocks", 16007, 32)
    frames = query("frames", tiny)
    assert len(frames) == len(rows) == 501
    for frame, row in zip(frames, rows):
        assert frame["offset"] == int(row["offset"]) and frame["length"]*8 == int(row["bits"])
    details = query("inspect", tiny)
    assert [entry["packet"] for entry in details] == frames
    assert len(groove("inspect", tiny).splitlines()) == 1+2*len(frames)
    print("verified oversized frames, 501-row streaming reports, seek targets, storage totals and padding checks")


if __name__ == "__main__":
    check()
