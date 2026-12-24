import json
import shutil
import struct

from reference import Case, assemble, call, groove, metadata, query, write_wave


class Metadata(Case):
    def test_tags_change_nothing_else(self):
        blocks, audio = metadata(self.flac)
        blocks[1:1] = [(2, b"gruv\x00\xff\x17\tapplication\x00"), (1, bytes(36))]
        source, saved, target, back = [self.work / n for n in ("source.flac", "saved.json", "tagged.flac", "back.flac")]
        source.write_bytes(assemble(blocks, audio))
        saved.write_bytes(groove("tags", source, "--json"))
        edits = ["--set", "artist=Left", "--add", "ARTIST=Right", "--add", "TITLE=Raíz = Rain"]
        plan = query("tags", source, *edits)
        groove("tags", source, *edits, "-o", target)
        self.assertEqual(query("tags", target), plan)
        self.assertEqual(target.stat().st_size, source.stat().st_size)
        found, payload = metadata(target)
        self.assertEqual(payload, audio)
        self.assertEqual([b for b in found if b[0] not in (1, 4)], [b for b in blocks if b[0] not in (1, 4)])
        self.assertEqual(call("metaflac", "--show-tag=ARTIST", target).decode().splitlines(), ["artist=Left", "ARTIST=Right"])
        self.assertDecodes(target, self.pcm)
        groove("tags", target, "--load", saved, "--pad", "0", "-o", back)
        self.assertEqual(metadata(back), ([b for b in blocks if b[0] != 1], audio))
        groove("tags", back, "--clear", "--pad", "65537", "-o", self.work / "roomy.flac")
        self.assertEqual(metadata(self.work / "roomy.flac")[0][-1], (1, bytes(65537)))

    def test_pictures_move_between_groove_and_metaflac(self):
        png, jpeg = self.work / "cover.png", self.work / "back.jpg"
        for picture, size in [(png, "64x48"), (jpeg, "32x96")]:
            call("ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size={size}:rate=1", "-frames:v", "1", "-threads", "1", picture)
        call("metaflac", f"--import-picture-from=3||Front||{png}", self.flac)
        album, saved, changed, plain = [self.work / n for n in ("album.flac", "saved.png", "changed.flac", "plain.flac")]
        groove("art", self.flac, "--add", "4", jpeg, "--description", "Übersicht", "-o", album)
        front, back = [row["picture"] for row in query("art", album)]
        self.assertEqual([front[k] for k in ("role", "width", "height", "media")], [3, 64, 48, "image/png"])
        self.assertEqual([back[k] for k in ("role", "width", "height", "description")], [4, 32, 96, "Übersicht"])
        self.assertEqual(call("metaflac", "--export-picture-to=-", album), png.read_bytes())
        groove("art", album, "--extract", "0", "-o", saved)
        self.assertEqual(saved.read_bytes(), png.read_bytes())
        groove("art", album, "--front", jpeg, "-o", changed)
        self.assertEqual(call("metaflac", "--export-picture-to=-", changed), jpeg.read_bytes())
        groove("art", changed, "--drop", "all", "-o", plain)
        self.assertEqual(query("art", plain), [])
        self.assertEqual(metadata(plain)[1], metadata(self.flac)[1])
        link = b"cover.png"
        block = struct.pack(">II3s6I", 3, 3, b"-->", 0, 0, 0, 0, 0, len(link)) + link
        linked = self.work / "linked.flac"
        linked.write_bytes(assemble(metadata(plain)[0] + [(6, block)], metadata(plain)[1]))
        groove("art", linked, "--extract", "0", "-o", self.work / "none", code=2)

    def test_cue_sheets_are_byte_for_byte_those_of_metaflac(self):
        for rate, stamps in [(44100, ["00:00:00", "00:00:60", "00:01:00", "00:01:20"]), (16000, ["0", "12737", "16129", "30000"])]:
            with self.subTest(rate=rate):
                pcm = bytes((i * 37 + i // 71) % 256 for i in range(rate * 8))
                source, theirs, mine, back, bare = [self.work / f"{n}-{rate}.flac" for n in ("source", "theirs", "mine", "back", "bare")]
                call("flac", "-sf", "-o", source, write_wave(self.work / "cues.wav", pcm, rate=rate))
                cue = self.work / "sheet.cue"
                cue.write_text(f'CATALOG 1234567890123\nFILE "other.flac" FLAC\n  TRACK 01 AUDIO\n    FLAGS PRE\n    ISRC USXYZ1234567\n'
                               f"    INDEX 01 {stamps[0]}\n  TRACK 02 AUDIO\n    INDEX 00 {stamps[1]}\n    INDEX 01 {stamps[2]}\n    INDEX 02 {stamps[3]}\n")
                shutil.copyfile(source, theirs)
                call("metaflac", f"--import-cuesheet-from={cue}", theirs)
                sheet = [body for kind, body in metadata(theirs)[0] if kind == 5]
                groove("cues", source, "--load", cue, "-o", mine)
                self.assertEqual([body for kind, body in metadata(mine)[0] if kind == 5], sheet)
                self.assertEqual(metadata(mine)[1], metadata(source)[1])
                cue.write_bytes(groove("cues", theirs, "--text"))
                shutil.copyfile(source, back)
                call("metaflac", f"--import-cuesheet-from={cue}", back)
                self.assertEqual([body for kind, body in metadata(back)[0] if kind == 5], sheet)
                saved = self.work / f"sheet-{rate}.json"
                saved.write_bytes(groove("cues", mine, "--json"))
                groove("cues", mine, "--drop", "-o", bare)
                self.assertNotIn(5, [kind for kind, _ in metadata(bare)[0]])
                groove("cues", bare, "--load", saved, "-o", self.work / f"loaded-{rate}.flac")
                self.assertEqual([body for kind, body in metadata(self.work / f"loaded-{rate}.flac")[0] if kind == 5], sheet)
                wrong = json.loads(saved.read_text())
                wrong["tracks"][-1]["offset"] += 588
                saved.write_text(json.dumps(wrong))
                groove("cues", source, "--load", saved, "-o", self.work / "none.flac", code=2)
