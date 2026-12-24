import base64
import json
import math
import os
import re
import shutil
import struct
import subprocess

from reference import REPOSITORY, Case, call, ffmpeg_pcm, groove, query, raw_pcm, write_wave

BROWSER = os.environ.get("CHROME") or next(filter(None, map(shutil.which, ["google-chrome", "chromium", "chromium-browser"])), "chromium")
HARNESS = """
const saved=new Map(),addressOf=URL.createObjectURL.bind(URL)
URL.createObjectURL=blob=>{const url=addressOf(blob);saved.set(url,blob);return url}
"""
COMMON = """
(async()=>{
    const assert=(condition,name)=>{if(!condition) throw new Error(name)}
    const get=id=>document.getElementById(id)
    const click=id=>get(id).click()
    const change=(id,value)=>{get(id).value=value;get(id).dispatchEvent(new Event("change"))}
    const slide=(id,value)=>{get(id).value=value;get(id).dispatchEvent(new Event("input"))}
    const press=(key,options={})=>document.body.dispatchEvent(new KeyboardEvent("keydown",{bubbles:true,key,...options}))
    try{
        assert(document.documentElement.scrollWidth<=window.innerWidth,"the page is wider than the window")
        CHECKS
        document.body.textContent="PAGE_PASSED"
    }catch(error){document.body.textContent="PAGE_FAILED "+error.message+" "+error.stack}
})()
"""


def page_data(path):
    return json.loads(re.search('<script type="application/json" id="study">(.*?)</script>', path.read_text())[1])


class Pages(Case):
    def browse(self, page, checks):
        html = page.read_text().replace("<script>", f"<script>{HARNESS}</script><script>", 1)
        fixture = self.work / "fixture.html"
        fixture.write_text(html.replace("</body>", f"<script>{COMMON.replace('CHECKS', checks)}</script></body>"))
        for width in [500, 1280]:
            done = subprocess.run([
                BROWSER, "--headless=new", "--no-sandbox", "--no-first-run", "--disable-extensions", "--disable-gpu", "--mute-audio",
                "--disable-background-networking", "--autoplay-policy=no-user-gesture-required", "--virtual-time-budget=6000",
                f"--user-data-dir={self.work}/profile", f"--window-size={width},890", "--dump-dom", fixture.as_uri(),
            ], capture_output=True, timeout=60)
            self.assertIn(b"<body>PAGE_PASSED", done.stdout, done.stdout[-600:].decode())

    def test_a_study_plays_exactly_the_chosen_samples(self):
        title = 'Daybreak </script><b>split</b> & "relay"'
        for source in [self.wav, self.flac]:
            page = self.work / f"{source.suffix[1:]}.html"
            groove("study", source, page, "--range", 999, 8420, "--title", title)
            html = page.read_text()
            self.assertFalse(str(source) in html or "<b>split</b>" in html or "wasm-unsafe-eval" in html)
            data = page_data(page)
            self.assertEqual(data["options"]["title"], title)
            self.assertEqual(base64.b64decode(data["preview"])[44:], self.pcm[4 * 999:4 * 8420])
            self.browse(page, """
                assert(get("title").textContent===options.title,"title")
                get("markerList").firstChild.click()
                assert(Number(get("start").value)===channels[0].peak_at,"peak selection")
                click("all")
                change("start",range.start+23)
                assert(Number(get("end").value)===range.end,"the end stays")
                press("ArrowRight",{shiftKey:true})
                assert(Number(get("timeline").getAttribute("aria-valuenow"))===range.start+24,"one sample ahead")
                click("all")
                click("loop")
                click("soloB")
                assert(get("soloB").getAttribute("aria-pressed")==="true","channel")
                if(data.format==="FLAC"){
                    click("next")
                    assert(get("packetData").textContent.includes("LPC"),"models of the frame")
                    click("frameSelect")
                    assert(start===1024&&end===2048,"second frame")
                    click("prev")
                    click("frameSelect")
                    assert(start===999,"first frame is clamped")
                }else assert(get("frameSelect").hidden,"a WAVE file has no frames")
                click("all")
                await play()
                assert(source.loop&&buffer.numberOfChannels===2&&get("playLabel").textContent==="Pause","playback")
                click("play")
                assert(get("playLabel").textContent==="Play","stop")
                click("shortcuts")
                assert(get("help").open,"help")
            """)

    def test_the_map_selects_windows_and_notes(self):
        page = self.work / "map.html"
        groove("study", self.flac, page, "--range", 400, 8500, "--map", "0", "--size", "1024", "--tune")
        view = page_data(page)["spectrum"]
        self.assertEqual([view["grid"]["columns"], len(view["columns"]), view["notes"][0]["name"]], [29, 29, "A4"])
        self.assertEqual(len(base64.b64decode(view["pixels"])), 29 * 513)
        self.browse(page, """
            assert(!get("viewTools").hidden&&mapVisible,"map visible")
            assert(get("peaks").textContent.includes("A4")&&get("tone").textContent.includes("A4"),"pitch")
            click("linearView")
            assert(!logarithmic,"linear scale")
            click("logView")
            slide("floor",72)
            assert(get("floorValue").textContent.includes("72"),"dynamic range")
            const box=get("timeline").getBoundingClientRect()
            get("timeline").dispatchEvent(new PointerEvent("pointermove",{clientX:box.left+box.width/2,clientY:box.top+box.height/2}))
            assert(get("probe").textContent.includes("dBFS"),"probe")
            click("slice")
            assert(start===400&&end===1424,"window")
            get("line").firstElementChild.click()
            assert(start===mapData.notes[0].start&&end===mapData.notes[0].end,"note")
            press("v")
            assert(get("reading").hidden&&!mapVisible,"wave view")
        """)

    def test_a_review_shows_tracks_repairs_and_a_gain_audition(self):
        pcm = bytearray()
        for i in range(32000):
            loud = 0.2 if i < 16000 else 1
            pcm.extend(struct.pack("<hh", *[round(32767 * loud * a * math.sin(math.tau * 997 * i / 8000)) for a in (0.7, 0.3)]))
        master, cue, repaired, page = [self.work / n for n in ("master.flac", "sheet.cue", "repaired.flac", "review.html")]
        call("flac", "-sf", "-b", "576", "-o", master, write_wave(self.work / "take.wav", pcm, rate=8000))
        cue.write_text("TRACK 01 AUDIO\nINDEX 01 0\nTRACK 02 AUDIO\nINDEX 01 16000\n")
        call("metaflac", f"--import-cuesheet-from={cue}", "--set-tag=TITLE=Evening", master)
        groove("reconcile", self.damaged(master, "bad.flac", [7]), master, "-o", repaired)
        groove("study", repaired, page, "--review", "--ceiling", "-1.25", "--tracks")
        self.assertEqual(page_data(page)["review"]["csv"].encode(), groove("loudness", master, "--csv"))
        self.browse(page, """
            assert(get("historyDownload").href.startsWith("blob:"),"history")
            assert(get("chapters").children[1].textContent.includes("LUFS"),"track levels")
            const original=get("download").href
            assert(get("pickShort").disabled,"too early for three seconds")
            slide("historySlider",36)
            click("pickShort")
            assert(start===8000&&end===32000,"three seconds")
            slide("historySlider",8)
            click("pickMoment")
            assert(start===6400&&end===9600,"400 milliseconds")
            get("reviewMarks").querySelector("[data-kind=restored]").click()
            assert(start===2032&&end===6608,"repair")
            change("target",2)
            click("preview")
            assert(auditionGain===data.review.proposals[2].multiplier&&get("download").href===original,"only the playback changes")
            click("original")
            assert(auditionGain===1,"bypass")
            get("chapters").children[1].click()
            assert(start===16000&&end===32000,"second track")
            press(",")
            assert(start===0&&end===16000,"track back")
        """)

    def test_a_rehearsal_loops_the_notes_that_need_work(self):
        score, take, raw, page = [self.work / n for n in ("lesson.duet", "take.wav", "raw.wav", "rehearsal.html")]
        score.write_text("duet 120 432\nA4 18\n_ 6\nG4 24 -22\n")
        groove("duet", score, "-o", raw, "--voice", "nylon")
        write_wave(take, bytes(2000 * 4) + ffmpeg_pcm(raw, "s16le") + bytes(400 * 4), rate=16000)
        groove("study", take, page, "--range", 400, "end", "--score", score, "--count-in", "0:00.1", "--map", "1", "--tune", "--columns", "18")
        report = query("coach", score, take, "--start", "2000", "--partials")
        self.assertEqual([page_data(page)["rehearsal"]["report"], report["centered"]], [report, 1])
        self.browse(page, """
            assert(get("mapRef").textContent.includes("432")&&get("grade").textContent.includes("1 / 2"),"summary")
            get("passages").firstChild.click()
            assert(start===2000&&end===8000,"count-in")
            assert(get("harmonicBars").children.length===8,"harmonics")
            click("flagNext")
            assert(start===10000&&end===18000&&get("pitchVerdict").textContent.includes("flat"),"next note")
            click("loopTake")
            assert(loop&&monitor===2,"player")
            click("loopOther")
            assert(loop&&monitor===1,"guide")
            click("loopBoth")
            assert(loop&&monitor===0,"both")
            click("stopLoop")
            assert(!loop&&!source,"stop")
        """)

    def test_the_editor_mixes_exactly_what_the_program_renders(self):
        edit = dict(version=1, title='Parallel </script> & "glass"', rate=44100, samples=9137, region=dict(start=503, end=8501), cuts=[
            dict(start=600, end=4044, gain=799, fade_in=143), dict(start=2201, end=8129, join=515, fade_out=727, reverse=True)])
        recipe, page, master = self.work / "session.json", self.work / "editor.html", self.work / "mix.flac"
        recipe.write_text(json.dumps(edit))
        groove("editor", self.flac, page, "--edit", recipe, "--review")
        groove("montage", self.flac, recipe, "-o", master)
        self.assertEqual(page_data(page)["editor"]["edit"], json.loads(groove("montage", master)))
        expected = base64.b64encode(raw_pcm(master)).decode()
        self.browse(page, """
            const blob=id=>saved.get(get(id).href)
            const read=async()=>JSON.parse(await blob("saveEdit").text())
            const sound=async()=>new Uint8Array(await blob("saveMix").arrayBuffer())
            const count=()=>get("clipList").children.length
            const first=await read()
            assert(JSON.stringify(first)===JSON.stringify(data.editor.edit),"same decisions")
            const pcm=await sound()
            assert(btoa(String.fromCharCode(...pcm.slice(44)))==="EXPECTED","same samples as the program")
            change("mixAt",4000)
            click("splitHere")
            assert(count()===3&&(await read()).cuts[1].reverse,"split a reversed clip")
            const divided=await sound()
            assert(divided.length===pcm.length&&divided.every((v,i)=>pcm[i]===v),"a split changes no sample")
            click("undo")
            change("mixAt",3200)
            click("splitHere")
            assert(count()===2&&get("editMessage").dataset.error==="true"&&get("editMessage").textContent.includes("outside fades"),"no split in an overlap")
            change("mixAt",4000)
            click("trimStart")
            assert((await read()).cuts.length===1&&(await read()).cuts[0].join===0,"trim the start")
            click("undo")
            change("mixAt",2444)
            click("trimEnd")
            assert((await read()).cuts[0].end===3044,"trim the end")
            click("undo")
            click("mixLoop")
            click("mixPlay")
            assert(!get("mixAudio").paused&&get("mixAudio").loop,"play the mix")
            await play()
            assert(get("mixAudio").paused&&source,"the source stops the mix")
            get("clipList").lastChild.click()
            assert(!source&&start===2201&&end===8129,"select a clip")
            change("gain",520)
            click("reverse")
            const changed=await read()
            assert(changed.cuts[1].gain===520&&!changed.cuts[1].reverse,"properties")
            const before=get("saveEdit").href
            change("join",7000)
            assert(get("editMessage").textContent.includes("Clip 2")&&get("saveEdit").href===before,"a wrong overlap changes nothing")
            assert(get("join").value==="515","the control goes back")
            click("duplicate")
            click("moveEarlier")
            click("removeClip")
            assert(count()===2,"move and remove")
            select(1200,1911)
            click("quietEdges")
            assert(start>1066&&start<1334&&end>1777&&end<2045,"quiet edges")
            click("appendClip")
            assert(count()===3&&(await read()).cuts[2].start===start,"append")
            select(2011,4500)
            click("replaceClip")
            assert((await read()).cuts[2].end===4500,"replace")
            click("undo")
            click("redo")
            assert((await read()).cuts[2].end===4500,"redo")
            change("mixTitle","New mix")
            assert((await read()).title==="New mix","title")
            const transfer=new DataTransfer()
            transfer.items.add(new File([JSON.stringify(first)],"original.json",{type:"application/json"}))
            get("openFile").files=transfer.files
            get("openFile").dispatchEvent(new Event("change"))
            for(let i=0;i<80&&count()!==2;i++) await new Promise(resolve=>setTimeout(resolve,10))
            assert(JSON.stringify(await read())===JSON.stringify(first),"open a saved list")
        """.replace("EXPECTED", expected))

    def test_the_picture_of_the_file_becomes_the_cover(self):
        cover, album, page = self.work / "cover.png", self.work / "album.flac", self.work / "cover.html"
        call("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=64x48:rate=1", "-frames:v", "1", "-threads", "1", cover)
        groove("art", self.flac, "--front", cover, "-o", album)
        groove("study", album, page, "--art", "0", "--title", "Reflection")
        self.assertEqual(base64.b64decode(page_data(page)["image"]["bytes"]), cover.read_bytes())
        self.browse(page, """
            await get("thumbnail").decode()
            assert(get("thumbnail").naturalWidth===64&&get("sleeve").hidden,"cover")
            click("coverButton")
            assert(get("coverDialog").open,"large cover")
        """)

    def test_the_example_edit_opens(self):
        song, page = self.work / "song.wav", self.work / "song.html"
        groove("demo", song)
        groove("editor", song, page, "--edit", REPOSITORY / "examples" / "turning.json")
        self.browse(page, """assert(get("mixWave").width>0&&get("clipList").children.length>1,"clips")""")
