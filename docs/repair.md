# Repair a recording

## Is it damaged?

```console
$ groove demo song.wav
$ groove encode song.wav song.flac
$ groove verify song.flac
Every frame is intact: 384000 samples, 24000 Hz, 16 bits, 2 channels
94 frames of 3072 to 4096 samples and 1236 to 10829 bytes
2 seek points, 0 cue tracks, 0 pictures
The audio matches its MD5 digest.
```

`verify` decodes every frame and compares its two checksums, the seek points, the cue sheet and the MD5 digest of the whole sound. This prints only the files of a collection that have a problem:

```sh
find Music -name '*.flac' -exec groove verify {} \; > /dev/null
```

## Save what is left

This breaks a copy, so that there is something to repair:

```console
$ cp song.flac hurt.flac
$ printf broken | dd of=hurt.flac bs=1 seek=300000 conv=notrunc 2> /dev/null
$ groove verify hurt.flac
groove: hurt.flac: wrong checksum in the frame at byte 293284
$ groove salvage hurt.flac
379904 of 384000 samples are intact in 93 frames, 4096 are missing

First byte  End byte  First sample  End sample  Missing  Reason
    293284    302450        139264      143360     4096  wrong checksum
```

One frame of 4,096 samples is lost, about a sixth of a second. Groove doesn't invent sound without being asked. Allow it as much silence as the plan needs:

```console
$ groove salvage hurt.flac -o saved.flac --silence 4096
379904 of 384000 samples are intact in 93 frames, 4096 are missing

First byte  End byte  First sample  End sample  Missing  Reason
    293284    302450        139264      143360     4096  wrong checksum

saved.flac plays silence instead of the 4096 missing samples
$ groove tags saved.flac
GROOVE_SILENCE=[{"start":139264,"end":143360}]
```

The recording keeps its length, and the tag says where the silence is.

## With a second copy

If you have the same recording twice and both are damaged in different places, one complete file comes out:

```console
$ cp song.flac other.flac
$ printf broken | dd of=other.flac bs=1 seek=600000 conv=notrunc 2> /dev/null
$ groove reconcile hurt.flac other.flac -o whole.flac
The copies complete each other.

Samples              Count
in both copies      375808
only in the first     4096
only in the backup    4096
in neither               0
different                0

 Start     End  Source
139264  143360  backup
$ groove compare whole.flac song.wav
Equal: 384000 samples in 2 channels
```

The copies may be coded differently, but they have to come from the same source. Groove compares everything that both of them have, and refuses when a single sample differs. The file made by `salvage` is a valid copy too: its silence counts as missing.

## Limits

The beginning of the file, with its metadata, has to be readable, and it has to say how long the recording is. A checksum of 16 bits misses one damaged frame in 65,536, so compare with the original when you can.
