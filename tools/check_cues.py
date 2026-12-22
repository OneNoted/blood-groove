import json
import shutil
import wave

from check_metadata import fresh, parts
from verify import ROOT, call, groove


def disc(cd):
    name = "compact" if cd else "sample"
    wav = ROOT / f"{name}.wav"
    src = wav.with_suffix(".flac")
    rate = 44100 if cd else 16000
    total = 2 * rate
    audio = bytes((i*37 + i//71) % 256 for i in range(total*4))
    with wave.open(str(wav), "wb") as stream:
        stream.setparams((2, 2, rate, total, "NONE", ""))
        stream.writeframes(audio)
    call("flac", "-sf", "-b", "4096", "-o", src, wav)
    cue = ROOT / f"{name}.cue"
    stamps = ["00:00:00", "00:00:60", "00:01:00", "00:01:20"] if cd else ["0", "12737", "16129", "30000"]
    cue.write_text(f'''CATALOG 1234567890123
FILE "other.flac" FLAC
  TRACK 01 AUDIO
    FLAGS PRE
    ISRC USXYZ1234567
    INDEX 01 {stamps[0]}
  TRACK 02 AUDIO
    INDEX 00 {stamps[1]}
    INDEX 01 {stamps[2]}
    INDEX 02 {stamps[3]}
''')
    return src, cue, audio


def layout(path):
    blocks, _ = parts(path)
    return [body for kind, body in blocks if kind == 5]


def without_filename(text):
    return [line for line in text.splitlines() if not line.startswith(b"FILE ")]


def verify(cd):
    source, cue, _ = disc(cd)
    ref = fresh("reference-cues.flac")
    shutil.copyfile(source, ref)
    call("metaflac", f"--import-cuesheet-from={cue}", ref)
    dest = fresh("embedded-cues.flac")
    groove("cue", source, dest, "--load", cue)
    assert layout(dest) == layout(ref) and len(layout(ref)) == 1
    assert parts(dest)[1] == parts(source)[1]
    reference = call("metaflac", "--export-cuesheet-to=-", dest)
    written = groove("cues", ref, "--text")
    assert without_filename(reference) == without_filename(written)
    assert b"build/" not in written
    restored = fresh("cue-reimport.flac")
    shutil.copyfile(source, restored)
    text = ROOT / "exchange.cue"
    text.write_bytes(written)
    call("metaflac", f"--import-cuesheet-from={text}", restored)
    assert layout(restored) == layout(ref)
    raw = groove("cues", dest, "--json")
    sheet = json.loads(raw)
    assert sheet["cd"] == cd
    assert sheet["tracks"][1]["indices"][1]["offset"] == (8820 if cd else 3392)
    assert sheet["tracks"][2]["number"] == (170 if cd else 255)
    snapshot = ROOT / "exchange.json"
    snapshot.write_bytes(raw)
    bare = fresh("stripped-cues.flac")
    groove("cue", dest, bare, "--drop")
    assert not layout(bare)
    rebuilt = fresh("restored-cues.flac")
    groove("cue", bare, rebuilt, "--from-json", snapshot)
    assert layout(rebuilt) == layout(ref)
    call("flac", "-ts", rebuilt)
    sheet["tracks"][-1]["offset"] += 588
    snapshot.write_text(json.dumps(sheet))
    reject = fresh("invalid-cues.flac")
    groove("cue", source, reject, "--from-json", snapshot, reject=True)
    assert not reject.exists()


if __name__ == "__main__":
    verify(False)
    verify(True)
    print("verified exact FLAC cue blocks, CUE exchange, CD sectors, sample positions, JSON and removal")
