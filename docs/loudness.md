# Levels and loudness

```console
$ groove demo song.wav
$ groove measure song.wav
384000 samples, 24000 Hz, 16 bits, 2 channels

Channel  Peak dBFS      At  RMS dBFS  Offset  Full scale  Zeros
      0      -3.18  336953    -20.28   29.15           0    243
      1      -3.13  336953    -20.32   27.94           0    234

Correlation 0.98, mid -20.35 dBFS, side -40.31 dBFS
```

0 dBFS is the largest value a sample can have. **RMS** is the average power. A correlation of 1 means that both channels play the same, and a negative one means that they cancel each other in mono. `--columns 128 --json` gives the lowest, the highest and the average level of 128 equal parts, enough to draw a waveform.

## Silence and clipping

```console
$ groove marks song.wav --quiet 40 --hold 0:00.2
Samples up to 327 count as quiet, 24000 samples are one second

Kind    Start     End  Samples  Detail
take        0  374595   374595
quiet  374595  384000     9405  0 louder samples bridged
```

`marks` lists quiet passages, the takes between them, and places where a channel stays at its largest value, which can be clipping. `--quiet 40` counts everything below −40 dBFS as quiet, `--hold` is the shortest silence that counts, and `--bridge` forgives a few louder samples inside it.

## Loudness

```console
$ groove loudness song.wav
Measure         Value
Integrated      -18.91 LUFS
Range           1.77 LU, -20.25 to -18.47 LUFS
Loudest 400 ms  -15.29 LUFS
Loudest 3 s     -18.36 LUFS
Sample peak     -3.13 dBFS
Gate            -29.04 LUFS, 152 of 157 blocks above it
```

Loudness follows [ITU-R BS.1770](https://www.itu.int/rec/R-REC-BS.1770) and [EBU R 128](https://tech.ebu.ch/publications/r128). It weighs frequencies as the ear does and leaves out passages far below the rest. `--range` measures a part, `--timeline` prints a reading for every tenth of a second, and `--csv` writes them for a spreadsheet. It needs a sample rate from 8 to 192 kHz that five divides.

## Peaks between the samples

```console
$ groove headroom song.wav
Channel  Sample dBFS      At  Curve dBFS          At  Above ceiling  Longest
      0        -3.18  336953       -3.17  336952.875              0        0
      1        -3.13  336953       -3.12  336953.125              0        0

Room for 2.12 dB up to -1.00 dBFS, points above the ceiling are counted at 96000 Hz
```

The sound between two samples can be louder than both of them. `headroom` estimates it at four times the sample rate with the filter of BS.1770. It is an estimate: another filter finds slightly different peaks.

## A new level

```console
$ groove normalize song.wav --target -16
-18.91 LUFS now, a gain of 2.12 dB makes it -16.79 LUFS, held back by the ceiling of -1.00 dBFS
$ groove normalize song.wav --target -20 -o softer.flac
-18.91 LUFS now, a gain of -1.09 dB makes it -20.00 LUFS
The new file has -20.00 LUFS and 3.21 dB of room below the ceiling
```

Groove turns the whole recording up or down by one factor. It doesn't compress, limit or dither. `--ceiling` sets how high the peaks may go, −1 dBFS if you say nothing, and the plan tells you when that holds the gain back. This changes the samples, so keep the original.

`groove study song.flac review.html --review` makes a page that plays the recording at different targets before you decide.
