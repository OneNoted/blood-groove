import csv
import io
import json
import re

from check_loudness import close, levels, make_tone
from check_metadata import fresh
from check_study import browser
from verify import call, groove, query


def verify():
    wav = make_tone("review-take", 8000, [0.7,0.3], [0.2]*20+[1]*20)
    original = fresh("review-master.flac")
    call("flac", "-sf", "-b", "576", "-o", original, wav)
    cue = fresh("review.cue")
    cue.write_text("TRACK 01 AUDIO\nINDEX 01 0\nTRACK 02 AUDIO\nINDEX 01 16000\n")
    call("metaflac", f"--import-cuesheet-from={cue}", original)
    row = query("frames", original)[7]
    raw = bytearray(original.read_bytes())
    raw[row["offset"]+40] ^= 16
    bad = fresh("review-bad.flac")
    bad.write_bytes(raw)
    restored = fresh("review-restored.flac")
    groove("reconcile", bad, original, restored)
    html = fresh("review.html")
    groove("study", restored, html, "--review", "--ceiling", "-1.25", "--tracks")
    payload = re.search('<script type="application/json" id="study">(.*?)</script>', html.read_text())[1]
    result = json.loads(payload)["review"]
    close(result["integrated"]["lufs"], levels(wav)[-1]["I"], 0.06)
    assert result["csv"].encode() == groove("loudness", wav, "--csv")
    rows = list(csv.DictReader(io.StringIO(result["csv"])))
    assert len(rows) == 37 and rows[-1]["short_start"] == "8000"
    assert sum(int(x["retained"]) for x in rows) == result["integrated"]["retained"]
    assert len(result["cues"]) == 2 and result["cues"][0]["level"] < result["cues"][1]["level"]-12
    assert result["events"][-1]["kind"] == "restored"
    browser(html, '''
    assert(get("historyChart").width>0&&get("historyDownload").href.startsWith("blob:"),"history")
    assert(get("chapters").children[1].textContent.includes("LUFS"),"cue readings")
    const original=get("download").href
    const slider=get("historySlider")
    assert(get("pickShort").disabled,"insufficient history")
    slider.value=36
    slider.dispatchEvent(new Event("input"))
    get("pickShort").click()
    assert(start===8000&&end===32000,"three-second selection")
    slider.value=8
    slider.dispatchEvent(new Event("input"))
    get("pickMoment").click()
    assert(start===6400&&end===9600,"moment selection")
    get("reviewMarks").querySelector('[data-kind=restored]').click()
    assert(start===2032&&end===6608,"recovered region")
    get("target").value=2
    get("target").dispatchEvent(new Event("change"))
    get("preview").click()
    assert(auditionGain===data.review.proposals[2].multiplier&&get("download").href===original,"listening only")
    await play()
    assert(Math.abs(volume.gain.value-auditionGain*0.75)<0.0001,"linked gain")
    get("original").click()
    assert(auditionGain===1,"bypass")
    halt()
    ''')
    print("verified independent track levels, review CSV, gain audition and repair windows at three widths")


if __name__ == "__main__":
    verify()
