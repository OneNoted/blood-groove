# Practice with a score

Cairn is an exercise for six strings. Its left channel is a guide in perfect tune, and the right one is a player who isn't. [Open its page](https://onenoted.github.io/blood-groove/practice/) and compare the first two notes. Both beat against the guide about once a second, but the E is flat and the A is sharp. Your ear hears the distance, and the sign tells you which way to turn the peg.

This makes the same page:

```console
$ groove duet examples/cairn.duet -o cairn.wav --voice wire
$ groove study cairn.wav cairn.html --title Cairn --score examples/cairn.duet --map 1 --tune --columns 252
$ groove coach examples/cairn.duet cairn.wav | head -8
13 of 25 notes centered within 12 cents, 25 measured

Line  Note   Start     End   Cents  Span  Verdict
   3  E2         0    9167  -23.01  0.10  flat
   5  A2     10000   19167   17.04  0.02  sharp
   7  D3     20000   29167   -6.96  0.02  centered
   9  G3     30000   39167   20.99  0.08  sharp
  11  B3     40000   49167  -12.99  0.04  flat
```

In the page, choose a note to hear it alone and press L to repeat it. Green notes are within the tolerance, and orange ones are off or couldn't be measured.

## Your own take

Play the exercise from beginning to end, with its rests and at its tempo, and record it alone. Then give the recording to `coach`:

```sh
groove coach examples/cairn.duet take.flac --start 0:02 --tolerance 10
```

`--start` is where the score begins, for example after two seconds of counting in. The tolerance is in cents, hundredths of a semitone. Of a recording with several channels Groove takes the last, or the one you name with `--channel`.

Groove listens at a quarter, a half and three quarters of every note.

| Verdict | Meaning |
| --- | --- |
| `centered`, `flat`, `sharp` | The middle one of the readings, against the tolerance |
| `unstable` | The readings lie a semitone or more apart |
| `unclear` | Fewer than two of them had a clear pitch |
| `short` | The note is too short to measure |

It follows the clock and not the player, and it hears one voice, not an accompaniment.

`--partials` adds the strength of the first eight harmonics, which is where a wire string and a nylon one differ.

## Write a score

```text
duet 120 440
D4 24 -20 0
_ 12
A4 24 15 6
```

The first line has the tempo in quarter notes per minute, 40 to 200, and the pitch of A4, 390 to 500 Hz. Every other line is a note or a rest.

| Field | Values |
| --- | --- |
| Pitch | `C2` to `C6`, with `#` or `b`, or `_` for a rest |
| Length | 1 to 384, where a quarter note is 24 |
| Offset | How far the player is off, −100 to 100 cents. The guide never is. |
| Vibrato | Its depth, 0 to 60 cents |

A score has up to 128 notes and two minutes. `groove duet score.duet` prints it as a table, and `-o` renders it, with `--voice reed`, `wire` or `nylon` for the player. [Foxglove](../examples/foxglove.duet) is an example with rests and vibrato.
