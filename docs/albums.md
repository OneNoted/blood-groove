# Make an album

Herbarium is an album of three short pieces for a reed and a guide tone. Make the pieces, then look at the plan:

```console
$ groove duet examples/coltsfoot.duet -o coltsfoot.wav
$ groove duet examples/foxglove.duet -o foxglove.wav
$ groove duet examples/sea-holly.duet -o sea-holly.wav
$ groove album examples/herbarium.json coltsfoot.wav foxglove.wav sea-holly.wav
Track  Start     End  Samples  Output  Title      Recording
    1      0  128000   128000       0  Coltsfoot  coltsfoot.wav
    2      0    4000     4000  128000  Foxglove   silence
    2      0  160000   160000  132000  Foxglove   foxglove.wav
    3      0    6000     6000  292000  Sea Holly  silence
    3      0  144000   144000  298000  Sea Holly  sea-holly.wav

442000 samples, 16000 Hz, 16 bits, 2 channels
```

With `-o` the album is written. It is one FLAC file with a cue sheet, and the names of the tracks are in a tag:

```console
$ groove album examples/herbarium.json coltsfoot.wav foxglove.wav sea-holly.wav -o herbarium.flac
442000 samples, 0 frames copied unchanged, 110 coded anew
$ groove cues herbarium.flac
Track   Start   Music     End  Samples  Kind   ISRC
    1       0    5333  128000   128000  audio
    2  128000  132000  292000   164000  audio
    3  292000  298000  442000   150000  audio
```

`groove study herbarium.flac herbarium.html --tracks --review` makes a page where you can listen to every transition and see the loudness of each track.

## The manifest

[herbarium.json](../examples/herbarium.json) has one recording for each track. A track can also be put together from several:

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

| Field | Meaning |
| --- | --- |
| `input` | The number of the recording on the command line, from 1. Every one has to be used. |
| `start`, `end` | The part to take, all of it if you say nothing. Positions are written as text. |
| `silence` | Silence before the track |
| `pickup` | A length at the beginning of the track that belongs to the pause, such as breath or a pickup |
| `indices` | More marks inside the track, counted from where its music begins |
| `artists` | For the album, or for one track instead |
| `catalog`, `isrc`, `pre` | Catalog number of the album, code and pre-emphasis flag of a track |
| `cd` | `true` for a CD: 44.1 kHz, 16 bits, stereo, and every length a multiple of 588 samples. Groove checks this and doesn't round. |

The recordings need the same sample rate, precision and speakers. Whole frames of FLAC recordings are copied. The parts are put next to each other without a crossfade, so listen to the joints.

## Single tracks

```console
$ groove split herbarium.flac --gaps omit
Track   Start     End  Samples  Title
    1    5333  128000   122667  Coltsfoot
    2  132000  292000   160000  Foxglove
    3  298000  442000   144000  Sea Holly
$ groove split herbarium.flac --gaps omit -o herbarium
Track   Start     End  Samples  Title      Copied  Coded  File
    1    5333  128000   122667  Coltsfoot      30      1  herbarium-01.flac
    2  132000  292000   160000  Foxglove       40      0  herbarium-02.flac
    3  298000  442000   144000  Sea Holly      36      0  herbarium-03.flac
$ groove compare herbarium-02.flac foxglove.wav
Equal: 160000 samples in 2 channels
```

`--gaps next` keeps the pause with the track after it, which is the default, `--gaps previous` with the one before, and `--gaps omit` leaves the pauses out, also the recorded ones. If a file has only a cue sheet and no names, give them with `--credits`, as an album manifest or as [a list](../examples/foxglove.json).
