import base64
import json
import re
import struct

from check_metadata import assemble, fresh, parts
from check_study import browser
from verify import call, groove, reference


def images(source):
    return json.loads(groove("pictures", source, "--json"))


def cover_page(album, png):
    page = fresh("image-check.html")
    groove("study", album, page, "--art", "0", "--title", "Reflection")
    body = page.read_text()
    encoded = re.search('<script type="application/json" id="study">(.*?)</script>', body)
    data = json.loads(encoded[1])
    assert base64.b64decode(data["image"]["bytes"]) == png.read_bytes()
    assert "Description only" not in body
    browser(page, '''
    await get("thumbnail").decode()
    assert(get("thumbnail").naturalWidth===64,"width")
    assert(get("sleeve").hidden&&!get("coverButton").hidden,"image visible")
    get("coverButton").click()
    assert(get("coverDialog").open&&get("fullArt").src===get("thumbnail").src,"image viewer")
    get("coverDialog").close()
    ''')
    without = fresh("without-art.html")
    groove("study", album, without)
    assert base64.b64encode(png.read_bytes()) not in without.read_bytes()


def verify():
    _, original, _ = reference()
    _, audio = parts(original)
    png = fresh("spectrum-check.png")
    jpeg = fresh("inverse-check.jpg")
    for picture, size in [(png, "64x48"), (jpeg, "32x96")]:
        call("ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size={size}:rate=1",
             "-frames:v", "1", "-threads", "1", picture)
    call("metaflac", f"--import-picture-from=3||Description only||{png}", original)
    src = fresh("album-art.flac")
    groove("art", original, src, "--add", "4", jpeg, "--description", "Übersicht")
    a, b = images(src)
    assert (a["kind"], a["width"], a["height"], a["media"]) == (3, 64, 48, "image/png")
    assert (b["kind"], b["width"], b["height"], b["description"]) == (4, 32, 96, "Übersicht")
    assert src.read_bytes()[b["offset"]:b["offset"]+b["length"]] == jpeg.read_bytes()
    assert call("metaflac", "--export-picture-to=-", src) == png.read_bytes()
    exported = fresh("extracted.png")
    groove("extract-art", src, "0", exported)
    assert exported.read_bytes() == png.read_bytes()
    cover_page(src, png)
    changed = fresh("recovered-art.flac")
    groove("art", src, changed, "--front", jpeg, "--description", "Back to front")
    assert call("metaflac", "--export-picture-to=-", changed) == jpeg.read_bytes()
    assert len(images(changed)) == 2
    call("flac", "-ts", changed)
    plain = fresh("plain.flac")
    groove("art", changed, plain, "--drop", "all")
    assert images(plain) == [] and audio == parts(plain)[1] == parts(changed)[1]
    blocks, audio = parts(plain)
    link = b"cover.png"
    descriptor = struct.pack(">II3s6I", 3, 3, b"-->", 0, 0, 0, 0, 0, len(link)) + link
    linked = fresh("linked.flac")
    linked.write_bytes(assemble(blocks+[(6, descriptor)], audio))
    assert images(linked)[0]["linked"]
    dest = fresh("rejected-art")
    groove("study", linked, dest, "--art", "0", reject=True)
    groove("extract-art", linked, "0", dest, reject=True)
    groove("art", src, dest, "--add", "1", png, reject=True)
    assert not dest.exists()
    print("verified metaflac picture exchange, PNG/JPEG headers, removal, skipped links and offline display")


if __name__ == "__main__":
    verify()
