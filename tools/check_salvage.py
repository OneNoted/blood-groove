import json
from pathlib import Path
from tempfile import TemporaryDirectory

from check_encode import reference_pcm
from verify import ROOT, call, groove, query, reference


def recover(work, name, data, pcm, gaps, skip):
    source = work / f"{name}.flac"
    result = work / f"{name}-fixed.flac"
    source.write_bytes(data)
    original = source.read_bytes()
    report = query("salvage-plan", source)
    assert report["skipped"] == skip, report
    actual = [(g["start"], g["end"]) for g in report["damage"] if g["start"] != g["end"]]
    assert actual == gaps, (name, report)
    count = sum(b-a for a,b in gaps)
    assert report["missing"] == count and report["intact"]+count == len(pcm)//4
    if count:
        groove("salvage", source, result, "--silence", str(count-1), reject=True)
        assert not result.exists() and not list(work.glob(result.name+".groove-part*"))
    options = ["--silence", str(count)] if count else []
    assert json.loads(groove("salvage", source, result, "--json", *options)) == report
    assert source.read_bytes() == original
    expected = bytearray(pcm)
    for a,b in gaps:
        expected[4*a:4*b] = bytes(4*(b-a))
    reference_pcm(result, 16, expected)
    tag = call("metaflac", "--show-tag=GROOVE_SILENCE", result)
    if count:
        assert json.loads(tag.split(b"=", 1)[1]) == [{"start": a, "end": b} for a,b in gaps]
    else:
        assert not tag
    assert query("verify", result)["samples"] == len(pcm)//4
    return report


def verify(work):
    _, source, pcm = reference()
    rows = query("frames", source)
    a = [r["offset"] for r in rows]+[source.stat().st_size]
    raw = source.read_bytes()
    damaged = bytearray(raw)
    damaged[a[1]-1] ^= 1
    damaged[a[3]] = 0
    damaged[a[4]] = 0
    damaged[-1] ^= 1
    result = recover(work, "three", damaged, pcm, [(0,1024),(3072,5120),(8192,9137)],
                     a[1]-a[0]+a[5]-a[3]+a[9]-a[8])
    assert result["stale_seek"] == 1
    recover(work, "removed", raw[:a[5]]+raw[a[6]:], pcm, [(5120,6144)], 0)
    recover(work, "truncated", raw[:a[8]+14], pcm, [(8192,9137)], 14)
    junk = bytes(65535-(a[2]-a[0]))
    shifted = recover(work, "shift", raw[:a[2]]+junk+raw[a[2]:]+b"tail", pcm, [], len(junk)+4)
    assert shifted["stale_seek"] == 1
    recover(work, "duplicate", raw[:a[4]]+raw[a[3]:], pcm, [], a[4]-a[3])
    missing = work / "empty.flac"
    missing.write_bytes(raw[:a[0]])
    groove("salvage", missing, work / "all-silence.flac", "--silence", "9137", reject=True)
    assert not list(work.glob("all-silence*"))
    variable = work / "variable.flac"
    groove("assemble", variable, source, "0", "2079", source, "2079", "8192", source, "8192", "8197")
    rows = query("frames", variable)
    assert all(r["variable"] for r in rows)
    last = rows[-1]
    assert last["count"] == 5
    recover(work, "lost-five", variable.read_bytes()[:last["offset"]], pcm[:8197*4], [(8192,8197)], 0)
    print("verified independent CRC, header, truncation, duplication and missing frame recovery with exact PCM")


if __name__ == "__main__":
    with TemporaryDirectory(dir=ROOT) as folder:
        verify(Path(folder))
