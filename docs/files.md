# Convert and inspect

## WAV to FLAC and back

```console
$ groove demo song.wav
$ groove encode song.wav song.flac --tag "TITLE=Citrus FM"
$ groove compare song.wav song.flac
Equal: 384000 samples in 2 channels
$ groove decode song.flac again.wav
$ groove decode song.flac hook.wav --range 0:02 0:06
```

`demo` writes a song of sixteen seconds. `encode` reads WAV with 8 to 32 bits in whole numbers and up to eight channels, or a FLAC file that you want to code again. `decode` keeps the sample rate, the precision and the speakers. A full decode checks the MD5 digest as well.

`compare` works on any two recordings and looks at the samples, not at the files. It says where the first difference is and how large the largest, and exits with 1.

```console
$ groove demo short.wav --bars 2
$ groove compare song.wav short.wav
Different: 3599 of 96000 samples
The first is sample 92401 of channel 0, 3002 against 3000

Channel  Changed  Largest error
      0     3595           2502
      1     3596           2608
The lengths differ, 384000 against 96000 samples
```

## Settings of the encoder

| Option | Effect |
| --- | --- |
| `--lpc 12` | The longest linear predictor it tries, 0 to 12. Lower is faster and larger. |
| `--partitions 6` | How finely the leftover is split into groups, 0 to 8 |
| `--stereo auto` | `auto` tries all four ways to code a stereo block |
| `--direct` | Store the samples without prediction |
| `--block 4096` | Samples in a block, 16 to 65535 |
| `--seek 0:10` | Distance between seek points, 0 for none |
| `--range START END` | Encode only a part |

The defaults give the smallest files. They are about as small as those of `flac -8`, but take more than twice as long to write.

## Where the bits go

```console
$ groove info song.flac
FLAC, 384000 samples, 24000 Hz, 16 bits, 2 channels
Blocks of 4096 to 4096 samples
MD5 of the audio: a6098dc88306a2fc34ee5fb1f7c305b0
2 seek points

Byte  Size  Metadata
   8    34  STREAMINFO
  46    36  SEEKTABLE
  86    33  VORBIS_COMMENT
 119        audio frames

TITLE=Citrus FM
$ groove stats song.flac
756406 bytes, 49.25% of the plain samples

Part      Used by     Bits
metadata               952
framing               6032
padding                342
fixed          12   108766
linear        176  5935156

Stereo coding  Frames
left/side          52
side/right         41
mid/side            1

6319 residual partitions, 93 of them stored plain
```

`fixed` and `linear` are predictors: Groove guesses each sample from the ones before it and stores only the error. `groove frames song.flac` lists every frame with its place, its size and its stereo coding, and `--models` adds the predictor of each channel.

## Seek points

```console
$ groove locate song.flac 0:07.5
Sample 180000 is number 3872 of 4096 in the frame at byte 370907 (7488 bytes)
Found in 44 frames from the seek point at sample 0
$ groove reindex song.flac dense.flac --seek 0:01
$ groove locate dense.flac 0:07.5
Sample 180000 is number 3872 of 4096 in the frame at byte 371159 (7488 bytes)
Found in 3 frames from the seek point at sample 167936
```

A player that jumps into a song starts from the nearest seek point and reads on from there. `reindex` writes a new table and copies the audio as it is. `--seek 0` removes the table.
