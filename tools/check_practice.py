import json
import math
from pathlib import Path
import struct
import wave

from verify import ROOT, call, groove


def rising_hz(values, rate):
    turns = [i + (0 - a)/(b - a) for i, (a, b) in enumerate(zip(values, values[1:]))
             if a <= 0 < b]
    assert len(turns) > 10
    return (len(turns) - 1) * rate / (turns[-1] - turns[0])


def foxglove():
    score = Path("examples/foxglove.duet")
    path = ROOT / "practice-foxglove.wav"
    path.unlink(missing_ok=True)
    chart = json.loads(groove("exercise", score, "--json"))
    assert chart["bpm"] == 108 and chart["reference"] == 440
    assert chart["end"] == 160000 and len(chart["notes"]) == 16
    groove("duet", score, path)
    groove("duet", score, path, reject=True)
    with wave.open(str(path), "rb") as stream:
        assert stream.getparams()[:4] == (2, 2, 16000, 160000)
        frames = stream.readframes(160000)
    assert call("ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-") == frames
    left, right = zip(*struct.iter_unpack("<hh", frames))
    assert max(map(abs, left + right)) < 32767
    positions = [0, 36, 48, 72, 108, 120, 144, 168, 192, 216, 252, 264, 288, 312, 336, 360]
    pitches = [62, 65, 69, 72, 71, 67, 64, 65, 62, 69, 67, 64, 65, 69, 72, 74]
    last = 0
    for event, tick, midi in zip(chart["notes"], positions, pitches, strict=True):
        target = 440 * 2 ** ((midi-69)/12)
        a, b = event["start"], event["end"]
        assert a == round(tick * 16000 * 60 / (108*24))
        assert not any(left[last:a]) and not any(right[last:a])
        assert abs(rising_hz(left[a+480:b-640], 16000)-target) < 0.05
        if not event["vibrato"]:
            hz = rising_hz(right[a+480:b-640], 16000)
            assert abs(1200*math.log2(hz/target)-event["cents"]) < 1
        last = b
    assert not any(left[last:]) and not any(right[last:])
    result = json.loads(groove("coach", score, path, "--json"))
    assert result["measured"] == 16 and result["centered"] == 11
    assert [r["target"]["line"] for r in result["results"] if r["verdict"] != "centered"] == [5, 7, 14, 24, 28]
    print("verified sixteen guide pitches, intended offsets, rests, timing and five rehearsal flags")


def external_take():
    score = ROOT / "solo.duet"
    score.write_text("duet 120 442\nA4 24\nC5 24\n")
    path = ROOT / "solo-session.wav"
    src = path.with_suffix(".flac")
    rate = 12000
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, rate, rate*2, "NONE", ""))
        sample = lambda i: round(20000 * math.sin(math.tau * 442*2**(-21/1200) * i/rate))
        stream.writeframes(bytes(rate*2) + b"".join(struct.pack("<h", sample(i)) for i in range(rate//2)) + bytes(rate))
    call("flac", "-sf", "-b", "576", "-S", "0", "-S", "12000", "-o", src, path)
    result = json.loads(groove("coach", score, src, "--start", "0:01", "--json"))
    a, b = result["results"]
    assert a["target"]["start"] == rate and a["verdict"] == "flat" and abs(a["cents"]+21) < 0.4
    assert b["verdict"] == "unclear" and b["cents"] is None
    groove("coach", score, src, "--start", "12001", reject=True)
    score.write_text("duet 120 442\nA4 24\nH4 24\n")
    groove("exercise", score, reject=True)
    print("verified an independent mono FLAC take, count-in, detuning and missed notes")


if __name__ == "__main__":
    foxglove()
    external_take()
