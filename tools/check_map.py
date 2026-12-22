import base64
import json
import re

from check_study import browser
from verify import ROOT, groove, reference


def verify():
    wav, flac, _ = reference()
    maps = []
    for path in [wav, flac]:
        out = ROOT / f"map-{path.suffix[1:]}.html"
        out.unlink(missing_ok=True)
        args = ("--range", "400", "8500", "--map", "0", "--size", "1024", "--tune")
        groove("study", path, out, *args)
        payload = re.search('<script type="application/json" id="study">(.*?)</script>', out.read_text())
        data = json.loads(payload[1])
        view = data["spectrum"]
        maps.append(view)
        count = view["grid"]["columns"]
        assert count == len(view["columns"]) == 29
        assert view["notes"][0]["name"] == "A4"
        assert abs(view["notes"][0]["cents"]) < 2
        pixels = base64.b64decode(view["pixels"])
        assert len(pixels) == count * 513
        assert view["columns"][0]["center"] == 912
        assert view["columns"][-1]["center"] == 8500 - 512
        assert pixels[10] > pixels[-513 + 10]
        assert abs(view["columns"][0]["peaks"][0]["hz"] - 440) < 1
        if path == flac:
            browser(out, '''
            assert(!get("viewTools").hidden&&mapVisible,"map visible")
            assert(get("peaks").textContent.includes("A4"),"spectrum peaks")
            assert(get("tone").textContent.includes("A4"),"tuning")
            get("linearView").click()
            assert(!logarithmic,"linear scale")
            get("logView").click()
            get("floor").value=72
            get("floor").dispatchEvent(new Event("input"))
            assert(get("floorValue").textContent.includes("72"),"dynamic range")
            const bounds=get("timeline").getBoundingClientRect()
            get("timeline").dispatchEvent(new PointerEvent("pointermove",{
                clientX:bounds.left+bounds.width/2,clientY:bounds.top+bounds.height/2
            }))
            assert(get("probe").textContent.includes("dBFS"),"frequency probe")
            get("slice").click()
            assert(start===400&&end===1424,"select FFT window")
            get("line").firstElementChild.click()
            assert(start===mapData.notes[0].start&&end===mapData.notes[0].end,"select note")
            document.body.dispatchEvent(new KeyboardEvent("keydown",{bubbles:true,key:"v"}))
            assert(get("reading").hidden&&get("notes").hidden&&!mapVisible,"wave view")
            get("mapView").click()
            assert(mapVisible&&!get("reading").hidden,"toggle map")
            assert(document.documentElement.scrollWidth<=window.innerWidth,"map width")
            ''')
    assert maps[0] == maps[1]
    print("verified map bins, A4 pitch, peak and note selection, controls and responsive layout")


if __name__ == "__main__":
    verify()
