# Spectrum and pitch

## What sounds in a chord

```console
$ groove demo song.wav
$ groove spectrum song.wav --range 0 0:01
11 windows of 4096 samples, 5.86 Hz apart, A4 at 440 Hz

    Hz    dBFS  Note   Cents
 73.85  -21.04  D2     10.26
146.63  -24.62  D3     -2.40
440.03  -28.58  A4      0.10
175.14  -29.70  F3      5.17
261.53  -30.94  C4     -0.61
 57.26  -31.39  A#1   -30.32
329.55  -32.88  E4     -0.42
659.22  -33.77  E5     -0.09
```

`spectrum` cuts the passage into windows of 4,096 samples, averages them and lists the strongest frequencies with the nearest note. A positive number of cents is sharp. A longer `--size`, up to 32768, separates low notes better, and a shorter one follows quick changes. `--channel` takes a number, `mid` or `side`. `--json` has the level of every frequency.

A single string already makes many of these peaks, its overtones, so the strongest one isn't always the note that was played.

## The tuning of one voice

```console
$ groove demo bass.wav --bars 2 --stem bass
$ groove pitch bass.wav --low 45 --high 250
15 notes in 185 windows, A4 at 440 Hz

Start    End  Note  Cents  Spread  Clarity %
    0  14592  D2     0.10    1.31      99.01
15616  17152  D2    -5.02    3.70      99.76
18176  23296  D3    -2.03    2.13      96.77
23808  28416  A2     1.32    2.57      97.42
29952  32000  A2     7.46    5.10      94.90
34048  38656  D2    -2.39    5.28      95.17
40192  41216  A2     8.82    1.56      90.83
43264  44288  G#1    2.05   16.82      94.30
48896  61696  G1    -1.49    4.21      99.59
63232  65280  G1    -7.00    9.44      99.02
66304  70912  G2     0.83    3.36      96.22
72448  80128  D2     0.35    4.90      96.25
82176  85760  G1     0.58    7.41      96.95
87296  88832  D2    -4.92   26.89      89.14
90880  94464  B1     0.48    9.84      93.67
```

`pitch` follows a single voice or instrument and groups steady stretches into notes. **Spread** is how far the pitch moves within a note, by vibrato or by sliding. **Clarity** is how well the wave repeats itself, and everything under 85 % is left out. It loses its way when several notes sound at once.

| Option | Use |
| --- | --- |
| `--low`, `--high` | The range in hertz where you expect the voice |
| `--reference 442` | Another A4 |
| `--gate 45` | Ignore everything below −45 dBFS |
| `--clarity 95` | Leave out more attacks and noise |
| `--json` | Every single reading, also the rejected ones |

`groove study bass.wav bass.html --map 0 --tune` draws the pitch over a spectrogram that you can play. To compare a take with what is written, see [Practice with a score](practice.md).
