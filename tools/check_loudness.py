import json
import math
import struct
import wave

from verify import ROOT, call, groove


def levels(path, extra=""):
    output = call("ffmpeg", "-v", "error", "-i", path, "-af",
                  f"{extra}ebur128=metadata=1:peak=sample,ametadata=mode=print:file=-", "-f", "null", "-")
    result = []
    for line in output.decode().splitlines():
        if line.startswith("frame:"):
            result.append({})
        elif line.startswith("lavfi.r128."):
            key, value = line.split("=")
            result[-1][key.removeprefix("lavfi.r128.")] = float(value)
    return result


def make_tone(name, rate, channels, pattern):
    path = ROOT / f"{name}.wav"
    pcm = bytearray()
    for i in range(len(pattern)*rate//10):
        gain = pattern[10*i//rate]
        for c, amplitude in enumerate(channels):
            hz = 997 if c != 3 else 82
            x = gain*amplitude*math.sin(math.tau*hz*i/rate)
            pcm.extend(struct.pack("<h", round(32767*x)))
    with wave.open(str(path), "wb") as stream:
        stream.setparams((len(channels), 2, rate, 0, "NONE", ""))
        stream.writeframes(pcm)
    return path


def close(got, wanted, tolerance):
    assert abs(got-wanted) <= tolerance, (got, wanted)


def compare(path):
    report = json.loads(groove("loudness", path, "--timeline", "--json"))
    rows = levels(path)
    assert len(report["timeline"]) == len(rows)-3
    for point, expected in zip(report["timeline"], rows[3:]):
        if expected["M"] > -70:
            close(point["momentary"], expected["M"], 0.008)
        if expected["S"] > -70:
            close(point["short_term"], expected["S"], 0.008)
    close(report["integrated"]["lufs"], rows[-1]["I"], 0.05)
    close(report["sample_peak"]/32768, rows[-1]["sample_peak"], 0.00055)
    return report


def verify():
    stereo = make_tone("steps", 16000, [0.8, 0.4], [1]*22+[0.01]*27+[0.27]*20+[1]*20)
    mix = compare(stereo)
    assert mix["integrated"]["retained"] < mix["integrated"]["audible"]
    history = levels(stereo, "apad=pad_dur=1.5,")
    audible = [row["S"] for row in history[29:] if row["S"] >= -70]
    gate = 10*math.log10(sum(10**(db/10) for db in audible)/len(audible))-20
    good = sorted(db for db in audible if db >= gate)
    for position, field in [(0.1, "low"), (0.95, "high")]:
        expected = good[math.floor((len(good)-1)*position+0.5)]
        close(mix["range_lu"][field], expected, 0.008)
    flac = stereo.with_suffix(".flac")
    call("flac", "-sf", "-b", "1024", stereo)
    part = json.loads(groove("loudness", flac, "--range", "1041", "0:01.701", "--json"))
    raw = json.loads(groove("loudness", stereo, "--range", "1041", "0:01.701", "--json"))
    close(part["integrated"]["lufs"], raw["integrated"]["lufs"], 1e-8)
    assert part["range"]["start"] == 1041 and part["range_lu"] is None
    mono = compare(make_tone("calibration", 48000, [1.0], [1]*8))
    close(mono["integrated"]["lufs"], -3.01, 0.04)
    compare(make_tone("pair", 44100, [1.0, 0.3], [0.26]*7))
    surround = compare(make_tone("cinema", 48000, [0.12,0.12,0.08,0.98,0.24,0.3], [1]*6))
    assert surround["sample_peak"] > 32000
    silent = make_tone("subwoofer", 48000, [0,0,0,0.98,0,0], [1]*5)
    low = json.loads(groove("loudness", silent, "--json"))
    assert low["sample_peak"] > 32000 and low["integrated"]["lufs"] is None
    print("verified 997 Hz calibration, gated stereo, surround, LFE, post-roll percentiles and FLAC excerpt")


if __name__ == "__main__":
    verify()
