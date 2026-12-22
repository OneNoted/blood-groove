import json
from pathlib import Path
from tempfile import TemporaryDirectory

from check_cues import disc
from check_study import browser
from verify import ROOT, call, groove


def verify(work):
    src, cue, pcm = disc(False)
    call("metaflac", f"--import-cuesheet-from={cue}", "--set-tag=TITLE=Evening", "--set-tag=ARTIST=Old", src)
    credits = work / "credit-details.json"
    credits.write_text(json.dumps([
        {"number": 1, "title": "After Hours"},
        {"number": 2, "title": "La luz", "artists": ["Nu", "Río"]},
    ]))
    for mode, left, right in [("next", 12737, 12737), ("previous", 16129, 16129), ("omit", 12737, 16129)]:
        args = (src, work / mode, "--credits", credits, "--gaps", mode, "--json")
        plan = json.loads(groove("split", *args, "--plan"))
        assert not list(work.glob(f"{mode}*"))
        result = json.loads(groove("split", *args))
        assert plan[0]["range"]["end"] == left and plan[1]["range"]["start"] == right
        assert result[1]["range"] == plan[1]["range"] and result[0]["tags"] == plan[0]["tags"]
        assert all(item["reused"] > 0 and item["rebuilt"] > 0 for item in result)
        for i, expected in enumerate([pcm[:4*left], pcm[4*right:]]):
            out = work / f"{mode}-0{i+1}.flac"
            assert call("ffmpeg", "-v", "error", "-i", out, "-f", "s16le", "-") == expected
            assert call("flac", "-dcs", "--force-raw-format", "--sign=signed", "--endian=little", out) == expected
            assert call("metaflac", "--show-tag=album", out) == b"ALBUM=Evening\n"
            tags = call("metaflac", "--show-tag=artist", out).decode().splitlines()
            assert tags == (["ARTIST=Nu", "ARTIST=Río"] if i else ["ARTIST=Old"])
            if not i:
                assert b"PRE_EMPHASIS=1" in groove("tags", out)
    page = work / "audition.html"
    groove("study", src, page, "--range", "1000", "18000", "--tracks", "--credits", credits, "--gaps", "previous")
    text = page.read_text()
    assert "credit-details" not in text and "Río" not in text
    browser(page, '''
    assert(data.chapters.length===2&&data.chapters.every(c=>c.partial),"partial tracks")
    get("chapters").children[1].click()
    assert(start===16129&&end===18000,"track selection")
    document.body.dispatchEvent(new KeyboardEvent("keydown",{bubbles:true,key:","}))
    assert(start===1000&&end===16129,"track back")
    document.body.dispatchEvent(new KeyboardEvent("keydown",{bubbles:true,key:"."}))
    assert(start===16129&&get("notice").textContent.includes("La luz"),"track ahead")
    ''')
    damaged = work / "later-corruption.flac"
    raw = bytearray(src.read_bytes())
    raw[-1] ^= 1
    damaged.write_bytes(raw)
    groove("split", damaged, work / "unsafe", reject=True)
    assert not list(work.glob("unsafe*"))
    second = work / "collision-02.flac"
    second.write_bytes(b"untouched")
    groove("split", src, work / "collision", reject=True)
    assert second.read_bytes() == b"untouched" and not (work / "collision-01.flac").exists()
    cue.write_text("TRACK 01 AUDIO\nINDEX 01 0\nTRACK 02 AUDIO\nINDEX 01 2\nTRACK 03 AUDIO\nINDEX 01 3\n")
    tiny = work / "tiny.flac"
    groove("cue", src, tiny, "--load", cue)
    groove("split", tiny, work / "micro")
    for i, expected in enumerate([pcm[:8], pcm[8:12], pcm[12:]]):
        out = work / f"micro-0{i+1}.flac"
        assert call("flac", "-dcs", "--force-raw-format", "--sign=signed", "--endian=little", out) == expected
    assert not list(work.glob("*.groove-part*"))
    print("verified three gap policies, tiny tracks, both decoders, artist tags, chapters and late failure cleanup")


if __name__ == "__main__":
    with TemporaryDirectory(dir=ROOT) as folder:
        verify(Path(folder))
