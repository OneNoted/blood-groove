from array import array
import math
import sys
import wave

from verify import ROOT, groove


def render(part):
    wav = ROOT / f"demo-{part}.wav"
    wav.unlink(missing_ok=True)
    groove("demo", wav, "--bars", "1", "--stem", part)
    with wave.open(str(wav), "rb") as stream:
        assert stream.getparams()[:4] == (2, 2, 24000, 48000)
        data = array("h", stream.readframes(48000))
    if sys.byteorder == "big":
        data.byteswap()
    assert data[:2] == data[-2:] == array("h", [0, 0])
    peak = max(map(abs, data))
    rms = math.sqrt(sum(x * x for x in data) / len(data))
    assert 400 < rms < 14000 and 1200 < peak < 32767, (part, rms, peak)
    return data


def verify():
    tracks = [render(part) for part in ["keys", "lead", "kit", "bass"]]
    mix = render("mix")
    errors = [abs(mixed - sum(values)) for mixed, values in zip(mix, zip(*tracks))]
    assert max(errors) <= 2 and sum(errors) / len(mix) < 0.6
    assert render("mix") == mix
    print("Citrus FM repeated exactly. Four separately rounded stems summed within two units at all 96,000 sample values.")


if __name__ == "__main__":
    verify()
