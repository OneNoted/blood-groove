import json
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from check_encode import reference_pcm
from verify import ROOT, call, groove, query, reference


def run_tests(work):
    _, src, pcm = reference()
    alternate = work / "separate.wav"
    alt = bytes(reversed(pcm))
    with wave.open(str(alternate), "wb") as stream:
        stream.setparams((2, 2, 44100, len(alt)//4, "NONE", ""))
        stream.writeframes(alt)
    album = {
        "title": "Niebla", "artists": ["Río", "Pau"],
        "tracks": [
            {"title": "Uno", "clips": [{"input": 1, "end": "2051"}]},
            {"title": "Dos", "silence": "21", "pickup": "5", "indices": ["40", "3500"],
             "clips": [{"input": 2, "start": "13", "end": "1650"},
                       {"input": 1, "start": "5131"}], "artists": ["Lua"]},
            {"title": "Tres", "silence": "16385", "clips": [{"input": 1, "end": "3"}]},
            {"title": "Cuatro", "silence": "5", "clips": [{"input": 2, "end": "4"}]},
        ]
    }
    manifest = work / "album.json"
    manifest.write_text(json.dumps(album))
    master = work / "mix.flac"
    before = json.loads(groove("album-plan", manifest, src, alternate, "--json"))
    assert not master.exists()
    result = json.loads(groove("album", manifest, master, src, alternate, "--json"))
    assert result["sheet"] == before["sheet"] == query("cues", master)
    assert result["items"] == before["items"] and result["rebuilt"] > 0 and result["reused"] >= 2
    expected = [pcm[:2051*4], bytes(21*4)+alt[13*4:1650*4]+pcm[5131*4:],
                bytes(16385*4)+pcm[:12], bytes(5*4)+alt[:16]]
    reference_pcm(master, 16, b"".join(expected))
    report = query("verify", master)
    assert report["cue_tracks"] == 4 and report["samples"] == sum(map(len, expected))//4
    cue = call("metaflac", "--export-cuesheet-to=-", master).decode()
    for index in ("INDEX 00 2051", "INDEX 01 2077", "INDEX 02 2117", "INDEX 03 5577"):
        assert index in cue
    meta = query("info", master)
    for position in [0,2051,2077,2117,5577,report["samples"]-4]:
        assert any(p["sample"] <= position < p["sample"]+p["count"] for p in meta["seek"]["points"])
    embedded = json.loads(groove("split", master, work / "song", "--plan", "--json"))
    assert embedded == json.loads(groove("split", master, work / "song", "--credits", manifest, "--plan", "--json"))
    page = work / "album.html"
    groove("study", master, page, "--tracks")
    assert "Cuatro" in page.read_text() and "separate.wav" not in page.read_text()
    groove("split", master, work / "song")
    for i, samples in enumerate(expected):
        path = work / f"song-{i+1:02}.flac"
        reference_pcm(path, 16, samples)
        assert not call("metaflac", "--show-tag=GROOVE_TRACKS", path)
        assert call("metaflac", "--show-tag=title", path).decode().strip() == "TITLE="+album["tracks"][i]["title"]
        tags = call("metaflac", "--show-tag=artist", path).decode().splitlines()
        assert tags == (["ARTIST=Lua"] if i == 1 else ["ARTIST=Río","ARTIST=Pau"])
    damaged = work / "corrupt.flac"
    damaged.write_bytes(src.read_bytes()[:-1])
    groove("album", manifest, work / "unsafe.flac", damaged, alternate, reject=True)
    assert not list(work.glob("unsafe*"))
    original = master.read_bytes()
    groove("album", manifest, master, src, alternate, reject=True)
    assert master.read_bytes() == original
    album["cd"] = True
    album["tracks"] = [
        {"title": "One", "clips": [{"input": 1, "end": "3528"}]},
        {"title": "Two", "clips": [{"input": 2, "end": "5292"}], "silence": "588"},
    ]
    manifest.write_text(json.dumps(album))
    cd = work / "disc.flac"
    groove("album", manifest, cd, src, alternate)
    cue = call("metaflac", "--export-cuesheet-to=-", cd).decode()
    assert "INDEX 00 00:00:06" in cue and "INDEX 01 00:00:07" in cue and "lead-out 170 9408" in cue
    reference_pcm(cd, 16, pcm[:3528*4]+bytes(588*4)+alt[:5292*4])
    print("verified album plans, mixed edits, PCM, cue seeks, credits, CD sectors and staging cleanup")


if __name__ == "__main__":
    with TemporaryDirectory(dir=ROOT) as folder:
        run_tests(Path(folder))
