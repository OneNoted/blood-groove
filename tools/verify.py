import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import wave


ROOT = Path("build")
ROOT.mkdir(exist_ok=True)


def call(*args, reject=False):
    result = subprocess.run(args, capture_output=True)
    if reject:
        assert result.returncode == 2 and b"groove:" in result.stderr, result
    elif result.returncode:
        raise AssertionError((args, result.stderr.decode()))
    return result.stdout


def groove(*args, reject=False):
    return call("transfusion", "run", "--", *args, reject=reject)


def query(cmd, path):
    return json.loads(groove(cmd, path, "--json"))


def reference():
    wav = ROOT / "glass.wav"
    src = wav.with_suffix(".flac")
    total = 9137
    samples = bytearray()
    for i in range(total):
        t = i / 44100
        left = round(27000 * math.sin(math.tau * 440 * t) * (1 - i / total))
        right = left // 2 + round(8250 * math.sin(math.tau * 880 * t))
        samples.extend(struct.pack("<hh", left, right))
    with wave.open(str(wav), "wb") as stream:
        stream.setparams((2, 2, 44100, total, "NONE", ""))
        stream.writeframes(samples)
    call("flac", "-sf", "-8", "-b", "1024", "-S", "0", "-S", "7100", "-T",
         "ARTIST=Río", "-T", "ARTIST=Glass", "-o", src, wav)
    return wav, src, samples


def verify():
    wav, src, samples = reference()
    info = query("info", wav)
    assert (info["stride"], info["total"], info["offset"]) == (4, len(samples) // 4, 44)
    meta = query("info", src)
    for field in ("channels", "rate", "bits", "total"):
        assert info[field] == meta["info"][field]
    expected = call("metaflac", "--show-md5sum", src).decode().strip()
    assert expected == meta["info"]["md5"] == hashlib.md5(samples).hexdigest()
    assert [row["value"] for row in meta["comments"]["fields"]] == ["Río", "Glass"]
    rows = query("frames", src)
    analysis = ROOT / "glass.ana"
    call("flac", "-saf", src, "-o", analysis)
    raw = [dict(pair.split("=") for pair in line.split()) for line in
           analysis.read_text().splitlines() if line.startswith("frame=")]
    assert len(rows) == len(raw) == 9
    coding = {"INDEPENDENT": 1, "LEFT_SIDE": 8, "RIGHT_SIDE": 9, "MID_SIDE": 10}
    for packet, expected in zip(rows, raw):
        assert packet["offset"] == int(expected["offset"])
        assert packet["count"] == int(expected["blocksize"])
        assert packet["length"] * 8 == int(expected["bits"])
        assert packet["assignment"] == coding[expected["channel_assignment"]]
    points = meta["seek"]["points"]
    assert [p["sample"] for p in points] == [0, 6144]
    assert points[1]["offset"] == rows[6]["offset"] - meta["audio"]
    damaged = bytearray(src.read_bytes())
    damaged[rows[4]["offset"] + 20] ^= 16
    bad = ROOT / "bad.flac"
    bad.write_bytes(damaged)
    groove("frames", bad, reject=True)
    print("Matched 9 frame boundaries, assignments, seek points, tags and PCM digest. Rejected a damaged frame.")


if __name__ == "__main__":
    verify()
