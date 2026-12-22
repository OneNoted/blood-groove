import json

from verify import ROOT, call, groove, reference


def parts(source):
    raw = source.read_bytes()
    assert raw[:4] == b"fLaC"
    cursor = 4
    blocks = []
    while True:
        code = raw[cursor]
        size = int.from_bytes(raw[cursor+1:cursor+4], "big")
        cursor += 4
        blocks.append((code & 127, raw[cursor:cursor+size]))
        cursor += size
        if code & 128:
            return blocks, raw[cursor:]


def assemble(blocks, audio):
    result = bytearray(b"fLaC")
    for i, (kind, body) in enumerate(blocks):
        result.append(kind | (128 if i + 1 == len(blocks) else 0))
        result.extend(len(body).to_bytes(3, "big"))
        result.extend(body)
    result.extend(audio)
    return bytes(result)


def fresh(filename):
    path = ROOT / filename
    path.unlink(missing_ok=True)
    return path


def verify():
    _, original, _ = reference()
    blocks, audio = parts(original)
    blocks.insert(1, (2, b"gruv\x00\xff\x17\tapplication\x00"))
    blocks.insert(2, (1, bytes(36)))
    src = ROOT / "with-application.flac"
    src.write_bytes(assemble(blocks, audio))
    source_bytes = src.read_bytes()
    tags = groove("tags", src, "--json")
    assert [t["value"] for t in json.loads(tags)] == ["Río", "Glass"]
    archive = ROOT / "previous.json"
    archive.write_bytes(tags)
    options = ["--set", "artist=Left", "--add", "ARTIST=Right", "--add", "TITLE=Raíz = Rain", "--json"]
    plan = json.loads(groove("tag-plan", src, *options))
    assert src.read_bytes() == source_bytes
    dest = fresh("revised.flac")
    assert plan == json.loads(groove("tag", src, dest, *options))
    assert json.loads(groove("tags", dest, "--json")) == plan["after"]
    assert plan["input_audio"] == plan["output_audio"]
    assert plan["output_bytes"] == dest.stat().st_size == len(source_bytes)
    revised, payload = parts(dest)
    assert payload == audio
    assert [b for b in revised if b[0] not in (1, 4)] == [b for b in blocks if b[0] not in (1, 4)]
    assert call("metaflac", "--show-tag=ARTIST", dest).decode().splitlines() == ["artist=Left", "ARTIST=Right"]
    assert call("metaflac", "--show-tag=title", dest).decode().strip() == "TITLE=Raíz = Rain"
    assert call("metaflac", "--show-md5sum", dest) == call("metaflac", "--show-md5sum", src)
    call("flac", "-ts", dest)
    groove("tag", src, dest, *options, reject=True)
    restored = fresh("restore-comments.flac")
    groove("tag", dest, restored, "--load", archive, "--pad", "0")
    result, payload = parts(restored)
    assert payload == audio and result == [b for b in blocks if b[0] != 1]
    with_padding = fresh("repad.flac")
    groove("tag", restored, with_padding, "--pad", "65537", "--clear")
    updated, payload = parts(with_padding)
    assert payload == audio and updated[-1] == (1, bytes(65537))
    assert groove("tags", with_padding) == b""
    multiline = fresh("notes.flac")
    archive.write_text(json.dumps([{"name": "LYRICS", "value": "Été\nSong=one\n"}]))
    groove("tag", src, multiline, "--load", archive, "--pad", "keep")
    assert json.loads(groove("tags", multiline, "--json")) == json.loads(archive.read_text())
    assert [b for b in parts(multiline)[0] if b[0] == 1] == [b for b in blocks if b[0] == 1]
    damaged = ROOT / "damage-tag.flac"
    damaged.write_bytes(source_bytes[:-1]+bytes([source_bytes[-1]^1]))
    bad = fresh("reject-tag.flac")
    groove("tag", damaged, bad, "--set", "TITLE=Damaged", reject=True)
    assert not bad.exists()
    assert src.read_bytes() == source_bytes
    print("verified tags, padding, offsets, untouched payloads, CRC rejection and exact metadata restoration")


if __name__ == "__main__":
    verify()
