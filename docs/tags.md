# Tags, pictures and cue sheets

These commands write a new file in which the audio frames are the same bytes as before. Groove checks every frame first, so a damaged recording is refused and not passed on. [Repair it](repair.md) before you tag it.

## Tags

```console
$ groove demo song.wav
$ groove encode song.wav song.flac --tag "TITLE=Citrus FM"
$ groove tags song.flac --set ALBUM=Studies --add "ARTIST=The Pier Quartet"
TITLE=Citrus FM
ALBUM=Studies
ARTIST=The Pier Quartet

                    Now    Then
File bytes       756406  756450
Audio starts at     119     163
Padding               0       0
Tags                  1       3
$ groove tags song.flac --set ALBUM=Studies --add "ARTIST=The Pier Quartet" -o tagged.flac
$ groove tags tagged.flac
TITLE=Citrus FM
ALBUM=Studies
ARTIST=The Pier Quartet
```

`--set` replaces every tag of that name, `--add` adds one more, `--drop` removes a name and `--clear` removes all. They take effect in the order clear, drop, set, add, whatever order you type them in. Names are compared without regard to case.

For values with several lines, print the list with `--json`, change it and give it back with `--load`.

## Room for later

A FLAC file keeps its tags in front of the audio. If they grow, everything behind them has to move, unless there is padding. `--pad 4096` leaves that many bytes free, `--pad 0` removes the padding and `--pad keep` doesn't touch it. The default uses the padding there is and tries to keep the audio where it was.

## Pictures

Take any PNG or JPEG as `cover.png`.

```console
$ groove art song.flac --front cover.png --description "Front sleeve" -o sleeve.flac
$ groove art sleeve.flac
Index  Role         Media      Width  Height  Bytes  Description
    0  Front cover  image/png    180     180   2568  Front sleeve
$ groove art sleeve.flac --extract 0 -o front.png
```

`--front` replaces the front cover. `--add ROLE FILE` adds a picture with one of the [21 roles](https://www.rfc-editor.org/rfc/rfc9639.html#section-8.8) of the format, for example 4 for the back cover. `--drop 0` removes a picture by its number and `--drop all` removes them all. The picture is copied whole, with everything your camera wrote into it.

## Cue sheets

A cue sheet divides one recording into tracks.

```console
$ groove duet examples/foxglove.duet -o fox.wav
$ groove encode fox.wav fox.flac
$ groove cues fox.flac --load examples/foxglove.cue -o chapters.flac
$ groove cues chapters.flac
Track  Start  Music     End  Samples  Kind   ISRC
    1      0      0   77037    77037  audio
    2  77037  80000  160000    82963  audio
```

The second track has a pause of 2,963 samples before its music. `--gaps next` counts such a pause to the track after it, `--gaps previous` to the one before it, and `--gaps omit` to neither. This only changes the list, not the file.

`--text` prints a cue file for other programs, and `--json` everything there is. `--load` takes both. In a cue file, `INDEX` counts samples, or minutes, seconds and CD frames for a CD. Titles don't fit into the cue sheet of a FLAC file. [Albums](albums.md) keep them in a tag.
