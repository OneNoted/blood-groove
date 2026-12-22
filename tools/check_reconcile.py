import json
import struct
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from check_encode import reference_pcm
from verify import ROOT, call, groove, query, reference


def damage(src, dest, selected):
    rows = query("frames", src)
    data = bytearray(src.read_bytes())
    for i in selected:
        packet = rows[i]
        data[packet["offset"]+packet["length"]-1] ^= 16
    dest.write_bytes(data)
    return dest


def attempt(work, label, left, right, ready):
    plan = json.loads(groove("reconcile-plan", left, right, "--json"))
    assert plan["ready"] is ready
    target = work / f"{label}-out.flac"
    result = groove("reconcile", left, right, target, "--json", reject=not ready)
    if ready:
        assert json.loads(result) == plan and target.is_file()
    else:
        assert not list(work.glob(target.name+"*"))
    return plan, target


def check(work):
    wav, source, samples = reference()
    alternate = work / "alternate.flac"
    call("flac", "-sf", "-b", "576", "-o", alternate, wav)
    cue = work / "source.cue"
    cue.write_text("TRACK 01 AUDIO\nINDEX 01 0\nTRACK 02 AUDIO\nINDEX 01 4050\n")
    groove("cue", source, work / "indexed.flac", "--load", cue)
    source = work / "indexed.flac"
    primary = damage(source, work / "primary.flac", [0,4,8])
    backup = damage(alternate, work / "backup.flac", [3,9,10])
    expected = [{"start":0,"end":1024},{"start":4096,"end":5120},{"start":8192,"end":9137}]
    for i, left in enumerate([primary, work / "patched.flac"]):
        if i:
            groove("salvage", primary, left, "--silence", "2993")
        plan, result = attempt(work, str(i), left, backup, True)
        assert plan["repairs"] == expected
        assert plan["borrowed"] == 2993 and plan["primary_only"] == 1728
        assert plan["shared"] == 4416 and plan["missing"] == 0
        reference_pcm(result, 16, samples)
        assert query("verify", result)["cue_tracks"] == 2
        assert not call("metaflac", "--show-tag=GROOVE_SILENCE", result)
        tag = call("metaflac", "--show-tag=GROOVE_RESTORED", result)
        assert json.loads(tag.split(b"=", 1)[1]) == expected
        assert call("metaflac", "--show-tag=ARTIST", result) == call("metaflac", "--show-tag=ARTIST", source)
    opposite, result = attempt(work, "opposite", backup, primary, True)
    assert opposite["borrowed"] == 1728
    reference_pcm(result, 16, samples)
    common = damage(alternate, work / "common.flac", [7])
    holes, _ = attempt(work, "holes", primary, common, False)
    assert holes["holes"] == [{"start":4096,"end":4608}]
    a = damage(source, work / "first.flac", [0,1,2,3])
    b = damage(source, work / "last.flac", [4,5,6,7,8])
    separate, _ = attempt(work, "disjoint", a, b, False)
    assert separate["shared"] == 0 and not separate["holes"]
    changed = work / "different.wav"
    value = struct.unpack_from("<h", samples, 4*8000+2)[0]
    struct.pack_into("<h", samples, 4*8000+2, value+1)
    with wave.open(str(changed), "wb") as stream:
        stream.setparams((2,2,44100,9137,"NONE",""))
        stream.writeframes(samples)
    conflict = work / "wrong.flac"
    groove("assemble", conflict, changed, "0", "8000", changed, "8000", "end")
    bad, _ = attempt(work, "conflict", primary, conflict, False)
    assert bad["conflicting"] == 1
    assert bad["first"] == {"at":8000,"channel":1,"primary":value,"backup":value+1}
    print("verified complementary damage, prior silence masks, disjoint copies and single-sample conflicts")


if __name__ == "__main__":
    with TemporaryDirectory(dir=ROOT) as folder:
        check(Path(folder))
