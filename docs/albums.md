# Make an album

Herbarium is a study of pitch and color in three short movements. The first rises from the low reed register. Foxglove turns the same minor third into a waltz, then Sea Holly opens an octave above the first melody. The left instrument stays at concert pitch throughout. Listen to the beats as the right instrument pulls away and comes back.

Use a fresh build directory or change the output names. Run from the project root after [building Groove](../README.md).

```sh
mkdir -p build
build/groove duet examples/coltsfoot.duet -o build/coltsfoot.wav
build/groove duet examples/foxglove.duet -o build/foxglove.wav
build/groove duet examples/sea-holly.duet -o build/sea-holly.wav
build/groove encode build/foxglove.wav build/foxglove.flac --seek 16000
build/groove album examples/herbarium.json build/coltsfoot.wav build/foxglove.flac build/sea-holly.wav
build/groove album examples/herbarium.json build/coltsfoot.wav build/foxglove.flac build/sea-holly.wav -o build/herbarium-master.flac
build/groove verify build/herbarium-master.flac
build/groove study build/herbarium-master.flac build/herbarium-review.html --review --ceiling -1.5 --tracks --map 1 --tune --size 1024 --columns 472
```

Open the HTML file and jump between movements with comma and period. The spectrogram and pitch track follow the reed. For a faster preview use only `--tracks` after the destination.

## Write a manifest

[Herbarium](../examples/herbarium.json) uses three sources, one per track. You can also build a track from several cuts.

```json
{
  "title": "Field Notes",
  "artists": ["The Pier Quartet"],
  "tracks": [
    {
      "title": "North",
      "clips": [
        {"input": 1, "end": "0:05"},
        {"input": 2, "start": "44100", "end": "0:04.25"}
      ]
    },
    {
      "title": "South",
      "artists": ["Pia", "Ven"],
      "silence": "0:00.500",
      "pickup": "0:00.25",
      "indices": ["0:01", "0:02"],
      "clips": [{"input": 2, "start": "0:04.25"}]
    }
  ]
}
```

Supply the audio paths after the manifest. The first path is input 1. Without `-o` the command only shows its plan, with `--json` as JSON. Use every supplied input and keep rate, precision and speaker layout identical across inputs. The plan reads recording headers and may scan a source if its duration is unknown. A readable plan does not guarantee every selected audio frame is intact.

All positions are strings. Use a sample count, a clock time such as `1:10.25`, or `end` for the end of a clip. Each clip starts at zero and plays to the end of its source unless trimmed. The last sample in the output precedes the requested end by one sample. These are direct joins. Trim at matching quiet points to avoid clicks.

Each track has one or more clips. Optional `silence` inserts zeros before the first clip. Optional `pickup` designates a duration of already recorded audio before the music starts. It keeps those samples in the master. Either creates an INDEX 00. INDEX 01 marks the first program sample. Further `indices` are increasing offsets from INDEX 01. The JSON plan includes the full cue sheet, with index offsets measured from the track boundary as in native FLAC. Input number zero in the plan indicates generated silence.

## Deliver tracks

```sh
build/groove cues build/herbarium-master.flac --gaps omit
build/groove split build/herbarium-master.flac
build/groove split build/herbarium-master.flac -o build/herbarium --gaps omit
build/groove compare build/herbarium-02.flac build/foxglove.wav
```

The default split associates gaps with the next track. Use `--gaps previous` to attach them to the preceding track, or `--gaps omit` to keep only program material. Omitting gaps also removes recorded pickups.

The master stores TITLE, ALBUM and ordered ARTIST fields. An optional track artist list overrides album artists on split. The GROOVE_TRACKS comment carries named credits bound to the exact cue sheet. Use `--credits examples/herbarium.json` on split or study to override them or restore names after removing that comment. A cue sheet alone contains track numbers and positions. Other players may show only numbers.

The manifest accepts `catalog` on the album, and `isrc` and `pre` on a track. The latter records a pre-emphasis flag without processing audio. The default sample-based sheet allows up to 254 tracks. Set `"cd": true` only with 44.1 kHz stereo 16-bit audio. Track and index boundaries and the final length must be multiples of 588 samples. CD mode accepts up to 99 tracks and writes a 150-sector lead-in field. The lead-in adds no PCM. No edits are rounded to sectors. These checks cover cue layout only.
