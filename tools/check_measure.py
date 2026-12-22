import json
from math import isclose, log10, sin, sqrt
from statistics import correlation, mean, pstdev
import struct
import wave

from verify import ROOT, call, groove


def soundcheck():
    wav = ROOT / "soundcheck.wav"
    src = wav.with_suffix(".flac")
    frames = []
    for i in range(9137):
        a = round(17000 * sin(0.113 * i)) + 6000
        b = a // -2 + 1500
        if i < 201 or 3991 <= i < 4542 or i >= 8822:
            a = b = 0
        if 4077 <= i < 4080:
            b = 1040
        if 1022 <= i < 1030:
            a = 32767
        if 8189 <= i < 8195:
            b = -32768
        frames.append((a, b))
    with wave.open(str(wav), "wb") as stream:
        stream.setparams((2, 2, 44100, len(frames), "NONE", ""))
        stream.writeframes(b"".join(struct.pack("<hh", *pair) for pair in frames))
    call("flac", "-fs", "-b", "1024", "-o", src, wav)
    return wav, src, frames


def rms(values):
    return sqrt(mean(x * x for x in values))


def db(value):
    return 20 * log10(value / 32768)


def close(x, y):
    assert isclose(x, y, rel_tol=1e-10, abs_tol=1e-8), (x, y)


def check_measure():
    wav, src, frames = soundcheck()
    start, end = 1017, 8411
    args = ["--bins", "53", "--range", str(start), str(end), "--json"]
    report = json.loads(groove("measure", src, *args))
    assert json.loads(groove("measure", wav, *args)) == report
    left, right = zip(*frames[start:end])
    for c, values in enumerate((left, right)):
        r = report["channels"][c]
        peak = max(map(abs, values))
        close(r["rms"], rms(values))
        close(r["rms_db"], db(rms(values)))
        close(r["peak_db"], db(peak))
        close(r["dc"], mean(values))
        close(r["ac_rms"], pstdev(values))
        close(r["crest_db"], 20 * log10(peak / rms(values)))
        assert r["peak_at"] == start + list(map(abs, values)).index(peak)
        assert r["endpoint_count"] == [8, 6][c] == r["longest_endpoint"]
        for i, row in enumerate(report["waveform"][c]):
            a = len(values) * i // 53
            b = len(values) * (i + 1) // 53
            assert row["start"] == start + a and row["end"] == start + b
            assert row["minimum"] == min(values[a:b]) and row["maximum"] == max(values[a:b])
            close(row["rms"], rms(values[a:b]))
    stereo = report["stereo"]
    close(stereo["correlation"], correlation(left, right))
    close(stereo["mid_db"], db(rms([(a + b) / 2 for a, b in zip(left, right)])))
    close(stereo["side_db"], db(rms([(a - b) / 2 for a, b in zip(left, right)])))
    print("Matched 106 waveform columns, level and correlation statistics and absolute endpoint positions.")


def check_marks():
    wav, src, frames = soundcheck()
    args = ["--hold", "150", "--bridge", "3", "--rails", "5", "--json"]
    report = json.loads(groove("marks", src, *args))
    assert report == json.loads(groove("marks", wav, *args))
    marks = report["marks"]
    assert [(r["start"], r["end"], r["interruptions"]) for r in marks["quiet"]] == [
        (0, 201, 0), (3991, 4542, 3), (8822, len(frames), 0)]
    assert [(r["start"], r["end"], r["channel"]) for r in marks["endpoints"]] == [
        (1022, 1030, 0), (8189, 8195, 1)]
    assert report["takes"] == [{"start": 201, "end": 3991}, {"start": 4542, "end": 8822}]
    print("Found both takes and both rail runs, bridging exactly three noisy positions.")


if __name__ == "__main__":
    check_measure()
    check_marks()
