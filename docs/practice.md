# Practice scores

Save this as `build/pair.duet`. Both notes last one beat with half a beat of rest between them.

```text
duet 120 440
D4 24 -20 0
_ 12
A4 24 15 6
```

```sh
mise run run -- exercise build/pair.duet
mise run run -- duet build/pair.duet build/pair.wav
mise run run -- coach build/pair.duet build/pair.wav
mise run run -- pitch build/pair.wav --channel 1
```

The first note begins at sample 0. The next one begins at 12000. The guide plays at concert pitch throughout. Only the performance follows the offsets and vibrato. Each note starts and ends at zero. The exported file is 16 kHz stereo with 16-bit integer samples.

## Notation

The first nonblank line contains `duet`, a tempo of 40 to 200 quarter notes per minute and an A4 reference of 390 to 500 Hz. Each following line describes one note or one rest. Separate fields with spaces or tabs. Blank lines have no effect.

| Field | Values |
| --- | --- |
| Pitch | Uppercase A through G, optional # or b and a single octave digit. The sounding range is C2 through C6. |
| Duration | 1 through 384 ticks. A quarter note lasts 24 ticks. |
| Offset | Optional signed whole cents from −100 through 100. Defaults to zero. |
| Vibrato | Optional depth from 0 through 60 cents. Include the offset before this value. Vibrato develops after 85 milliseconds. |

Use an underscore followed by a duration for silence. Exercises can contain up to 128 notes and two minutes of audio. The file must fit in 64 KiB of UTF-8. [Foxglove](../examples/foxglove.duet) is a longer example.

## Comparing a take

```sh
mise run run -- coach build/pair.duet take.flac --start 0:01 --channel 0 --tolerance 10 --json
```

Use a solo recording and include the full exercise, including written rests. The start position anchors the first tick of the score. It may be a sample number or a clock position. By default coach reads the only channel of a mono take or the second channel of a multichannel take.

At each of three checkpoints Groove examines up to half the note length, capped by the default pitch window at that sample rate. Notes shorter than 128 samples appear as `short`. Fewer than two voiced windows give `unclear`. A full semitone or more between the lowest and highest estimates gives `unstable`. Otherwise the median signed deviation determines whether the note is centered, flat or sharp. With two estimates, the median is their mean in cents. Tolerance accepts whole cents from 1 through 100.

The intended offsets never move the guide. Silence and uncertain pitch are separate from mistuning. Review rejected checkpoints in JSON and use their absolute sample ranges with `cut`, `spectrum` or `study`.
