import base64
import io
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import wave

from verify import ROOT, groove, reference


def browser(path, check):
    program = """
(async()=>{
    function assert(cond,name){if(!cond) throw new Error(name)}
    try {
        const get=id=>document.getElementById(id)
        assert(document.documentElement.scrollWidth<=window.innerWidth, "horizontal overflow")
        assert(get("title").textContent===options.title,"title")
        assert(get("wave").width>0,"draw waveform")
        assert(!get("markerList").hidden,"markers")
        get("markerList").firstChild.click()
        assert(Number(get("start").value)===channels[0].peak_at,"peak selection")
        get("all").click()
        get("start").value=range.start+23
        get("start").dispatchEvent(new Event("change"))
        assert(Number(get("end").value)===range.end,"preserve selection end")
        document.body.dispatchEvent(new KeyboardEvent("keydown",{bubbles:true,key:"ArrowRight",shiftKey:true}))
        assert(Number(get("timeline").getAttribute("aria-valuenow"))===range.start+24,"single sample step")
        get("all").click()
        get("loop").click()
        assert(get("loop").getAttribute("aria-pressed")==="true","loop")
        get("soloB").click()
        assert(get("soloB").getAttribute("aria-pressed")==="true","channel")
        CHECKS
        get("all").click()
        await play()
        assert(get("playLabel").textContent==="Pause","audio start")
        assert(source.loop&&buffer.numberOfChannels===2,"decoded channels")
        get("play").click()
        assert(get("playLabel").textContent==="Play","stop")
        get("shortcuts").click()
        assert(get("help").open,"shortcuts")
        document.body.textContent="ROOM_PASSED"
    }catch(error){document.body.textContent="ROOM_FAILED "+error.message}
})()
"""
    html = path.read_text().replace("</body>", "<script>" + program.replace("CHECKS", check) + "</script></body>")
    with TemporaryDirectory(dir=ROOT) as folder:
        local = Path(folder).absolute()
        fixture = local / "offline.html"
        fixture.write_text(html)
        for width in [320, 390, 1280]:
            result = subprocess.run([
                "chromium", "--headless", "--no-first-run", "--disable-background-networking",
                "--disable-extensions", "--disable-gpu", "--mute-audio",
                "--autoplay-policy=no-user-gesture-required", "--virtual-time-budget=6000",
                f"--user-data-dir={local}/profile", f"--window-size={width},890",
                "--dump-dom", fixture.as_uri()
            ], capture_output=True, timeout=20)
            assert result.returncode == 0, result.stderr[-300:]
            assert b"<body>ROOM_PASSED" in result.stdout, result.stdout[-280:]


def verify():
    wav, flac, pcm = reference()
    title = 'Daybreak </script><b>split</b> & "relay"'
    for source in [wav, flac]:
        study = ROOT / f"room-{source.suffix[1:]}.html"
        study.unlink(missing_ok=True)
        groove("study", source, study, "--range", "999", "8420", "--title", title)
        html = study.read_text()
        assert str(source) not in html and "<b>split</b>" not in html
        embedded = re.search('<script type="application/json" id="study">(.*?)</script>', html)
        data = json.loads(embedded[1])
        assert data["options"]["title"] == title
        with wave.open(io.BytesIO(base64.b64decode(data["preview"]))) as stream:
            assert stream.readframes(8000) == pcm[4 * 999:4 * 8420]
        if source == flac:
            assert data["packets"][0]["coding"][0]["kind"] == "lpc"
            check = '''
            get("next").click()
            get("frameSelect").click()
            assert(Number(get("start").value)===1024&&Number(get("end").value)===2048,"select packet")
            get("prev").click()
            get("frameSelect").click()
            assert(Number(get("start").value)===999,"clamped first packet")
            '''
        else:
            assert not data["packets"]
            check = 'assert(get("frameSelect").hidden,"wave source")'
        browser(study, check)
    print("Both offline studies passed PCM, title, playback, selection and keyboard checks at three widths.")


if __name__ == "__main__":
    verify()
