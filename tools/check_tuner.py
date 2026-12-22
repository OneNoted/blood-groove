import json
import math
import struct
import wave

from verify import ROOT, call, groove


def excerpt():
    path = ROOT / "intonation.wav"
    src = path.with_suffix(".flac")
    data = bytearray()
    for i in range(4608):
        if 256 <= i < 2048:
            angle = math.tau * (i - 256) * 220 * 2 ** (11/1200) / 8000
            x = 0.6 * math.sin(2*angle) + 0.25 * math.sin(3*angle)
        elif 2560 <= i < 4352:
            angle = math.tau * (i - 2560) * 329.6275569 * 2 ** (-17/1200) / 8000
            x = 0.35 * math.cos(angle)
        else:
            x = 0
        data.extend(struct.pack("<h", 1024 + round(32767*x)))
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, 8000, len(data)//2, "NONE", ""))
        stream.writeframes(data)
    call("flac", "-sf", "-b", "576", "-o", src, path)
    return path, src


def check():
    wav, src = excerpt()
    args = ("--size", "512", "--hop", "256", "--clarity", "96", "--json", "--range", "256", "4352")
    report = json.loads(groove("pitch", src, *args))
    assert json.loads(groove("pitch", wav, *args)) == report
    frames = report["frames"]
    assert len(frames) == 15
    for i, frame in enumerate(frames):
        assert frame["center"] == 512 + 256*i
        if i in (6, 8):
            assert frame["reason"] == "irregular" and frame["note"] is None
        if i == 7:
            assert frame["note"] is None and frame["reason"] == "quiet" and frame["ac_db"] is None
        if i < 6 or i > 8:
            expected = 11 if i < 6 else -17
            assert abs(frame["note"]["cents"]-expected) < 0.5
            assert frame["clarity"] > 0.99
    assert [n["name"] for n in report["notes"]] == ["A3", "E4"]
    for note, expected in zip(report["notes"], [11, -17]):
        assert abs(note["cents"]-expected) < 0.5
        assert note["spread"] < 0.5
    high = json.loads(groove("pitch", src, *args, "--low", "275"))
    assert [n["name"] for n in high["notes"]] == ["E4"]
    assert high["frames"][0]["reason"] == "range"
    assert b"No sustained" in groove("pitch", wav, "--minimum", "20", "--hop", "512")
    for args in [("--hop", "1"), ("--high", "3000"), ("--gate", "0"),
                 ("--range", "0", "16"), ("--channel", "mid")]:
        groove("pitch", src, *args, reject=True)
    print("verified pitch with missing fundamental, silent DC gap, cents, register and sample positions")


if __name__ == "__main__":
    check()
