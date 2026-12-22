import json
from random import Random
import wave

from check_decode import data_chunk
from verify import ROOT, call, groove, query, reference


def locate(path, sample):
    return json.loads(groove("locate", path, str(sample), "--json"))


def clip(src, start, end, samples, stride=4):
    dest = ROOT / "cursor.wav"
    dest.unlink(missing_ok=True)
    groove("decode", src, dest, str(start), str(end))
    assert data_chunk(dest) == samples[start * stride:end * stride]


def check_points():
    _, src, samples = reference()
    rows = query("frames", src)
    for i in [0, 1023, 1024, 6143, 6144, 6145, 8001, 9136]:
        actual = locate(src, i)
        assert actual["packet"] == rows[i // 1024]
        assert actual["displacement"] == i % 1024
        assert actual["anchor"]["sample"] == (6144 if i >= 6144 else 0)
    groove("locate", src, "9137", reject=True)
    original = query("info", src)
    audio = src.read_bytes()[original["audio"]:]
    dense = ROOT / "dense.flac"
    removed = ROOT / "removed.flac"
    for path in [dense, removed]:
        path.unlink(missing_ok=True)
    groove("reindex", src, dense, "1")
    groove("reindex", dense, removed, "0")
    for path, count in [(dense, 9), (removed, 0)]:
        meta = query("info", path)
        assert len(meta["seek"]["points"]) == count
        assert meta["info"] == original["info"] and meta["comments"] == original["comments"]
        assert path.read_bytes()[meta["audio"]:] == audio
        call("flac", "-st", path)
        clip(path, 6221, 9137, samples)
    assert locate(dense, 8355)["visited"] == 1
    assert locate(removed, 8355)["visited"] == 9
    print("All boundaries, anchor selection, dense and absent indices matched. Encoded audio stayed byte-identical.")


def check_sparse():
    _, src, samples = reference()
    original = src.read_bytes()
    meta = query("info", src)
    pos = next(b["offset"] for b in meta["blocks"] if b["kind"] == 3) + 4 + 18 + 8
    offset = meta["seek"]["points"][1]["offset"]
    header = bytearray(original[:meta["audio"]])
    gap = 300 * 1024 * 1024
    header[pos:pos + 8] = (offset + gap).to_bytes(8, "big")
    path = ROOT / "sparse.flac"
    try:
        with path.open("wb") as stream:
            stream.write(header)
            stream.seek(len(header) + offset + gap)
            stream.write(original[meta["audio"] + offset:])
        assert query("info", path)["audio"] == len(header)
        found = locate(path, 7311)
        assert found["packet"]["offset"] == gap + locate(src, 7311)["packet"]["offset"]
        assert found["read_bytes"] <= 65536
        clip(path, 6145, 8050, samples)
        failed = ROOT / "unavailable.wav"
        failed.unlink(missing_ok=True)
        groove("decode", path, failed, reject=True)
        assert not failed.exists() and not failed.with_name(failed.name + ".groove-part").exists()
    finally:
        path.unlink(missing_ok=True)
    scratch = ROOT / "unavailable.wav.groove-part"
    scratch.write_bytes(b"reserved")
    try:
        groove("decode", src, failed, reject=True)
        assert not failed.exists() and scratch.read_bytes() == b"reserved"
    finally:
        scratch.unlink()
    print("Read an intact late region beyond a sparse 300 MiB gap and rejected a full decode. Staged outputs stayed isolated.")


def check_windows():
    pcm = ROOT / "window.wav"
    src = ROOT / "window.flac"
    samples = Random(53).randbytes(4 * 51271)
    with wave.open(str(pcm), "wb") as stream:
        stream.setparams((2, 2, 44100, 51271, "NONE", ""))
        stream.writeframes(samples)
    call("flac", "-fs", "-0", "--lax", "--no-seektable", "-b", "24576", "-o", src, pcm)
    clip(src, 24550, 49166, samples)
    assert locate(src, 51270)["visited"] == 3
    modified = bytearray(src.read_bytes())
    modified[21] &= 240
    modified[22:26] = bytes(4)
    src.write_bytes(modified)
    dest = ROOT / "whole.wav"
    dest.unlink(missing_ok=True)
    groove("decode", src, dest)
    assert data_chunk(dest) == samples
    print("Frames larger than the first read window and an unknown total both yielded exact PCM.")


if __name__ == "__main__":
    check_points()
    check_sparse()
    check_windows()
