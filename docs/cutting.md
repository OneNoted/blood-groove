# Cut and join

```console
$ groove demo song.wav
$ groove encode song.wav song.flac --tag "TITLE=Citrus FM"
$ groove cut song.flac hook.flac 0:02 0:06
96000 samples, 23 frames copied unchanged, 2 coded anew
```

The passage begins and ends inside a frame, so these two frames are coded again. The 23 between them are copied. Only their sample number and their checksums change. Whether copied or coded, every sample stays what it was:

```console
$ groove decode song.flac part.wav --range 0:02 0:06
$ groove compare part.wav hook.flac
Equal: 96000 samples in 2 channels
```

## Join

Name the recordings in order. `@START-END` takes a part of one. Without `-o` you see the plan:

```console
$ groove join hook.flac song.wav@0:12-end
Piece   Start     End  Samples  Output  File
    1       0   96000    96000       0  hook.flac
    2  288000  384000    96000   96000  song.wav

192000 samples, 24000 Hz, 16 bits, 2 channels
$ groove join hook.flac song.wav@0:12-end -o remix.flac
192000 samples, 25 frames copied unchanged, 24 coded anew
```

FLAC and WAV can be mixed, but they need the same sample rate, precision and speakers. These are hard cuts: if two parts don't meet at a similar level you will hear a click. [A montage](montage.md) has crossfades.

## What happens to the rest of the file

The new file has the tags of the first recording, a new seek table and a new MD5 digest. Loudness tags are left out, since they described the whole recording. Pictures and cue sheets are left out too.

Sixteen samples are the least that a frame in the middle of a FLAC file can have. If a piece is shorter, Groove puts it together with its neighbor and codes both.
