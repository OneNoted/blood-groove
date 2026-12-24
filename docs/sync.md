# Line up two recordings

A camera and a recorder start at different moments. `align` finds the delay by comparing the sound. Here the two are made from one recording, the second one a quarter of a second late:

```console
$ groove demo song.wav --stem lead
$ groove solo song.wav recorder.flac 0
$ groove solo song.wav camera.flac 1 --range 0:00.25 end
$ groove align recorder.flac camera.flac --search 8000 --range 0:01 0:03
The take is 6000 samples (250.00 ms) early
The match is clear

Start    End  Delay  Match %  Next delay  Next %  Result
24000  72000  -6000    99.82       -5979  -84.64  distinct

In common: 378000 samples, reference from 6000 and take from 0
```

The take started 6,000 samples later, so its sound comes 6,000 samples early. **Match** is how well the two agree at that delay, and **next** is the best other delay. A result is `distinct` when the first is clearly better.

```console
$ groove align recorder.flac camera.flac --search 8000 --range 0:01 0:03 -o pair.flac
The take is 6000 samples (250.00 ms) early
The match is clear

Start    End  Delay  Match %  Next delay  Next %  Result
24000  72000  -6000    99.82       -5979  -84.64  distinct

In common: 378000 samples, reference from 6000 and take from 0
$ groove info pair.flac
FLAC, 378000 samples, 24000 Hz, 16 bits, 2 channels
Blocks of 16 to 4096 samples
MD5 of the audio: 65f800d1823de02155bc1252edc6295d
2 seek points

Byte  Size  Metadata
   8    34  STREAMINFO
  46    36  SEEKTABLE
  86    14  VORBIS_COMMENT
 100        audio frames
```

The new file has the first recording on the left and the second on the right, from the moment both were running.

## When it isn't sure

Music that repeats matches at several delays. Then Groove writes nothing and says so. Choose another `--range` with a sound that happens once, such as a clap. If you know the delay already, give it with `--shift`, also `--shift 0` for two files that share a clock.

`--checks 4` compares at four places. If the delay differs between them, the clocks of the two devices drift apart. Groove reports that but doesn't stretch a recording. Both need the same sample rate. `--pair 1 0` chooses the channel of each.
