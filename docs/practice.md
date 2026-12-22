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

## Practice with a wire string

[Cairn](../examples/cairn.duet) takes fifteen seconds. It starts with six open strings at 96 beats per minute. Compare the first two strings. Both produce a beat close to 1.09 Hz against their guides, yet the low E is flat and A is sharp. A beat alone tells you the distance between two frequencies. The sign of the measured cents tells you which way to tune.

```sh
mise run run -- duet examples/cairn.duet build/cairn.wav --voice wire
mise run run -- encode build/cairn.wav build/cairn.flac --seek 16000 --tag TITLE=Cairn
mise run run -- coach examples/cairn.duet build/cairn.flac --partials
mise run run -- study build/cairn.flac build/cairn.html --score examples/cairn.duet --map 1 --tune --columns 252
```

Play the take on its own and compare it with the other channel. A green score button indicates a centered note at the selected tolerance. Amber buttons include uncertain and missed readings. Click a button to select the entire scored note, then use Loop take. The spectrum over the source follows channel 1 even while you audition another channel.

The default voice is reed. Use `--voice wire` or `--voice nylon` for two different plucks. These model vibrating strings and a resonant body. They are synthesized performances. For a live solo, add `--score FILE.duet` to an export. Use `--count-in 0:02` to skip two seconds after the selected range begins. By default the last monitored channel is the take. Use `--take N` to choose another source channel in the pair. A mono study also works.

### Read the partials

The first partial H1 is the played fundamental from the central probe. H2 is twice that frequency. Groove evaluates up to eight such frequencies with a Hann window centered on the note. The strongest component is 0 dB in this relative display. The source spectrum uses dBFS. The JSON profile also includes absolute peak amplitudes, the exact sample interval and the dominant harmonic number.

A profile needs a stable assessment, a voiced middle window, at least four complete cycles and enough room below Nyquist. A blank value can mean that the signal was too short, a component was unresolved or it fell at least 120 dB below the strongest. The method samples harmonic frequencies directly. It does not search for inharmonic partials or identify individual notes in a chord.
