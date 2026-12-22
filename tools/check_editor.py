import base64
import json
import re
from pathlib import Path

from check_metadata import fresh
from check_study import browser
from verify import ROOT, groove, reference, call


def test_editor():
    _, source, _ = reference()
    edit = dict(version=1, title='Parallel </script> & "glass"', rate=44100, samples=9137,
                region=dict(start=503, end=8501),
                cuts=[dict(start=600, end=4044, gain=799, fade_in=143),
                      dict(start=2201, end=8129, join=515, fade_out=727, reverse=True)])
    recipe = ROOT / "session.json"
    recipe.write_text(json.dumps(edit))
    page = fresh("editor.html")
    groove("editor", source, page, "--edit", recipe, "--review")
    html = page.read_text()
    assert str(source) not in html and str(recipe) not in html and edit["title"] not in html
    assert "'wasm-unsafe-eval'" in html and "'unsafe-eval'" not in html
    data = json.loads(re.search('<script type="application/json" id="study">(.*?)</script>', html)[1])
    assert base64.b64decode(data["editor"]["wasm"]) == Path("build/timeline.wasm").read_bytes()
    assert data["options"]["range"] == edit["region"]
    assert data["review"]["peaks"]
    master = fresh("editor-mix.flac")
    groove("montage", source, recipe, master)
    canonical = json.loads(groove("montage-show", master))
    expected = call("flac", "-dsc", "--force-raw-format", "--endian=little", "--sign=signed", master)
    cropped = fresh("editor-crop.flac")
    shorter = ROOT / "shorter.json"
    shorter.write_bytes(groove("montage-slice", source, recipe, "300", "6000"))
    groove("montage", source, shorter, cropped)
    excerpt = call("flac", "-dsc", "--force-raw-format", "--endian=little", "--sign=signed", cropped)
    assert excerpt == expected[300 * 4:6000 * 4]
    groove("montage-slice", source, recipe, "3200", "end", reject=True)
    instrumented = ROOT / "editor-harness.html"
    instrumented.write_text(html.replace("<script>", """<script>
    const captured=new Map(),urlFor=URL.createObjectURL.bind(URL)
    URL.createObjectURL=blob=>{const url=urlFor(blob);captured.set(url,blob);return url}
    </script><script>""", 1))
    program = """
        const click=id=>get(id).click()
        const change=(id,value)=>{get(id).value=value;get(id).dispatchEvent(new Event("change"))}
        const blob=id=>captured.get(get(id).href)
        const read=async()=>JSON.parse(await blob("saveEdit").text())
        const count=()=>get("clipList").children.length
        assert(count()===2 && get("mixWave").width>0,"mounted editor")
        const saved=await read()
        assert(JSON.stringify(saved)===JSON.stringify(data.editor.edit),"canonical initial decisions")
        const pcm=new Uint8Array(await blob("saveMix").arrayBuffer())
        assert(new DataView(pcm.buffer).getUint32(40,true)===pcm.length-44,"WAVE header")
        assert(btoa(String.fromCharCode(...pcm.slice(44)))==="EXPECTED","all samples match decoded master")
        change("mixAt",4000)
        click("splitHere")
        assert(count()===3 && (await read()).cuts[1].reverse,"split reversed clip")
        const divided=new Uint8Array(await blob("saveMix").arrayBuffer())
        assert(divided.every((v,i)=>pcm[i]===v)&&divided.length===pcm.length,"split unchanged PCM")
        click("undo")
        change("mixAt",3200)
        click("splitHere")
        assert(count()===2 && get("editMessage").dataset.error==="true","refuse split inside overlap")
        change("mixAt",4000)
        click("trimStart")
        assert((await read()).cuts.length===1 && (await read()).cuts[0].join===0,"trim to reverse tail")
        click("undo")
        change("mixAt",2444)
        click("trimEnd")
        assert((await read()).cuts[0].end===3044,"trim end")
        click("undo")
        click("mixLoop")
        click("mixPlay")
        assert(!get("mixAudio").paused&&get("mixAudio").loop,"play looped mix")
        await play()
        assert(get("mixAudio").paused&&source,"source stops mix")
        get("clipList").lastChild.click()
        assert(!source && start===2201 && end===8129,"select reverse clip")
        change("gain",520)
        change("fade_in",50)
        click("reverse")
        const changed=await read()
        assert(changed.cuts[1].gain===520&&!changed.cuts[1].reverse&&changed.cuts[1].fade_in===50,"properties")
        const before=get("saveEdit").href
        change("join",7000)
        assert(get("editMessage").dataset.error==="true"&&get("saveEdit").href===before,"invalid join rollback")
        assert(get("join").value==="515","restored control")
        click("duplicate")
        click("moveEarlier")
        click("removeClip")
        assert(count()===2,"move and remove")
        select(1200,1911)
        click("quietEdges")
        assert(start>1066&&start<1334&&end>1777&&end<2045,"linked quiet edges")
        const slice=[start,end]
        click("appendClip")
        assert(count()===3&&(await read()).cuts[2].start===slice[0],"append")
        select(2011,4500)
        click("replaceClip")
        assert((await read()).cuts[2].end===4500,"replace")
        click("undo")
        assert((await read()).cuts[2].end===slice[1],"undo")
        click("redo")
        assert((await read()).cuts[2].end===4500,"redo")
        change("mixTitle","New mix")
        assert((await read()).title==="New mix","title")
        const transfer=new DataTransfer()
        transfer.items.add(new File([JSON.stringify(saved)],"original.json",{type:"application/json"}))
        get("openFile").files=transfer.files
        get("openFile").dispatchEvent(new Event("change"))
        for(let i=0;i<80&&count()!==2;i++) await new Promise(resolve=>setTimeout(resolve,10))
        assert(JSON.stringify(await read())===JSON.stringify(saved),"load saved list")
        assert(document.documentElement.scrollWidth<=window.innerWidth,"editor overflow")
    """
    assert canonical == data["editor"]["edit"]
    browser(instrumented, program.replace("EXPECTED", base64.b64encode(expected).decode()))
    empty = fresh("editor-default.html")
    groove("editor", source, empty, "--range", "100", "500")
    browser(empty, '''
        assert(data.editor.edit.samples===9137&&data.editor.edit.cuts[0].start===100,"default edit")
        assert(get("removeClip").disabled&&get("join").disabled,"first safety")
        get("duplicate").click()
        get("moveEarlier").click()
        assert(get("clipList").children.length===2&&!get("removeClip").disabled,"second clip")
    ''')
    target = fresh("editor-invalid.html")
    groove("editor", source, target, "--edit", recipe, "--range", "0", "8000", reject=True)
    assert not target.exists()
    ordinary = fresh("editor-plain.html")
    groove("study", source, ordinary)
    assert "wasm-unsafe-eval" not in ordinary.read_text() and "createMontageEngine" not in ordinary.read_text()
    print("Three offline widths matched native FLAC PCM, saved decisions, import, clip editing, undo and playback.")


if __name__ == "__main__":
    test_editor()
