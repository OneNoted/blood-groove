import json
import math
from pathlib import Path
import re
import struct
import wave

from check_metadata import fresh
from check_study import browser
from verify import ROOT, groove, call


def projection(samples, frequency, rate=16000):
    angle = math.tau * frequency / rate
    real = math.fsum(v * math.cos(angle * i) for i, v in enumerate(samples))
    imag = math.fsum(v * math.sin(angle * i) for i, v in enumerate(samples))
    return math.hypot(real, imag) * 4 / len(samples)


def window(data):
    return [v * (1 - math.cos(math.tau * i / len(data))) / 65536 for i, v in enumerate(data)]


def locate(samples, target):
    lower, upper = [target * 2 ** (cents / 1200) for cents in (-42, 42)]
    weighted = window(samples[::4])
    coarse = max(range(math.floor(lower), math.ceil(upper) + 1), key=lambda hz: projection(weighted, hz, 4000))
    lower, upper = coarse - 1, coarse + 1
    for _ in range(22):
        a = (2 * lower + upper) / 3
        b = (lower + 2 * upper) / 3
        if projection(weighted, a, 4000) < projection(weighted, b, 4000):
            lower = a
        else:
            upper = b
    return (lower + upper) / 2


def test_cairn():
    path = fresh("test-cairn.wav")
    score = Path("examples/cairn.duet")
    groove("duet", score, path, "--voice", "wire")
    frames = call("ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-")
    guide, take = zip(*struct.iter_unpack("<hh", frames))
    assert len(guide) == 240000 and max(map(abs, guide + take)) < 32767
    source = ROOT / "test-cairn.flac"
    call("flac", "-sf", "-b", "1152", "-o", source, path)
    result = json.loads(groove("coach", score, source, "--partials", "--json"))
    assert (result["measured"], result["centered"]) == (25, 13)
    for i, (num, error) in enumerate(zip([40, 45, 50, 55, 59, 64], [-23, 17, -7, 21, -13, 5])):
        target = 440 * 2 ** ((num - 69) / 12)
        a = i * 10000
        for pcm, offset in [(guide, 0), (take, error)]:
            observed = locate(pcm[a + 500:a + 8500], target)
            assert abs(1200 * math.log2(observed / target) - offset) < .35
            assert not any(pcm[a + 9167:a + 10000])
        item = result["results"][i]
        assert abs(item["cents"] - error) < .12
        assert abs(item["beats"] - abs(target - observed)) < .04
        spectrum = item["profile"]
        assert spectrum["dominant"] == 1 and len(spectrum["bands"]) == 8
        weighted = window(take[spectrum["start"]:spectrum["end"]])
        for h, band in enumerate(spectrum["bands"], 1):
            expected = projection(weighted, h * spectrum["fundamental"])
            assert abs(expected - band["amplitude"]) < 1e-8
    for item in result["results"]:
        target = item["target"]
        if not target["cents"] and not target["vibrato"]:
            assert guide[target["start"]:target["end"]] == take[target["start"]:target["end"]]
    print("Cairn matched six independent guide and played fundamentals, 48 partial projections and 25 stable assessments.")


def test_lesson():
    score = ROOT / "lesson-432.duet"
    score.write_text("duet 120 432\nA4 18\n_ 6\nG4 24 -22\n")
    raw = fresh("nylon.wav")
    groove("duet", score, raw, "--voice", "nylon")
    audio = ROOT / "count-in.wav"
    with wave.open(str(raw), "rb") as reader, wave.open(str(audio), "wb") as writer:
        writer.setparams(reader.getparams())
        writer.writeframes(bytes(2000 * 4) + reader.readframes(16000) + bytes(400 * 4))
    page = fresh("rehearsal.html")
    groove("study", audio, page, "--range", "400", "end", "--score", score,
           "--count-in", "0:00.1", "--map", "1", "--tune", "--columns", "18")
    html = page.read_text()
    assert str(score) not in html and score.name not in html
    data = json.loads(re.search('<script type="application/json" id="study">(.*?)</script>', html)[1])
    assert data["options"]["map"]["reference"] == 432
    report = json.loads(groove("coach", score, audio, "--start", "2000", "--partials", "--json"))
    assert data["rehearsal"]["report"] == report and report["centered"] == 1
    browser(page, """
        assert(get("mapRef").textContent.includes("432"),"calibration")
        assert(get("grade").textContent.includes("1 / 2"),"summary")
        assert(get("passages").children.length===2,"score length")
        assert(get("performanceCSV").href.startsWith("blob:"),"CSV")
        get("passages").firstChild.click()
        assert(start===2000&&end===8000,"count-in")
        assert(get("harmonicBars").children.length===8,"partials")
        get("harmonicBars").children[1].click()
        assert(get("harmonicRead").textContent.includes("H2"),"second partial")
        get("flagNext").click()
        assert(start===10000&&end===18000&&get("pitchVerdict").textContent.includes("flat"),"skip centered notes")
        get("loopTake").click()
        assert(loop&&monitor===2,"loop right")
        get("loopOther").click()
        assert(loop&&monitor===1,"loop left")
        get("loopBoth").click()
        assert(loop&&monitor===0,"loop both")
        get("stopLoop").click()
        assert(!loop&&!source,"stop")
        get("loop").click()
    """)
    invalid = fresh("short-study.html")
    groove("study", audio, invalid, "--score", score, "--count-in", "2401", reject=True)
    assert not invalid.exists()
    print("Calibrated 432 Hz rehearsal passed exact sample clock, flags, harmonics and loop controls at three widths.")


if __name__ == "__main__":
    test_lesson()
    test_cairn()
