# Rearrange a recording

[Turning Glass](../examples/turning.json) makes twelve seconds out of the sixteen of the demo song, with a phrase that answers backwards. You can [open it in the studio](https://onenoted.github.io/blood-groove/studio/) right away, or make the page yourself:

```console
$ groove demo song.wav
$ groove editor song.wav studio.html --edit examples/turning.json --title "Citrus FM"
```

Open `studio.html` in a browser. It is one file with the recording inside, works without a network and sends nothing. Whoever gets the file gets the recording too.

## Three things to try

1. Press **Play mix**. In the lower waveform the chosen clip is orange, and the shaded stripes are crossfades. Choose clip 02 and listen again: it plays backwards. Press **Reverse** to turn it around and **Undo** to go back.
2. Write 120000 into **At** and press **Split**. The third clip becomes two, and nothing sounds different until you change one of them. Set the **Gain** of the second half to 700. To take something out of the middle, split at both edges, choose the part between and press **Remove**.
3. Drag over the upper waveform to choose a new passage and press the space bar to hear it. **Quiet edges** moves both ends by up to three milliseconds to where the sound is weakest. Then **Append** it, or **Replace** the chosen clip.

The upper player always plays the original, the lower one the mix. The arrow keys move by a tenth of a second, and by one sample with Shift.

## Save the list and render it

**Save list** downloads your decisions as a JSON file. The page keeps 64 steps to undo, but forgets everything when you close it. The program renders the same list from the original, with every channel and at full precision:

```console
$ groove montage song.wav examples/turning.json
Clip   Start     End  Direction  Gain  Fade in  Fade out  Overlap  Output
   1       0   48000  forward     900      480         0        0       0
   2  144000  198000  reverse     720        0         0     6000   42000
   3  186000  240000  forward    1000        0         0     6000   90000
   4  236000  264000  forward     950        0         0     4000  140000
   5  236000  264000  reverse     870        0         0     4000  164000
   6  282000  384000  forward    1000        0      2400     6000  186000

Turning Glass: 288000 samples, 24000 Hz, 16 bits, 2 channels
$ groove montage song.wav examples/turning.json -o turning.flac
Clip   Start     End  Direction  Gain  Fade in  Fade out  Overlap  Output
   1       0   48000  forward     900      480         0        0       0
   2  144000  198000  reverse     720        0         0     6000   42000
   3  186000  240000  forward    1000        0         0     6000   90000
   4  236000  264000  forward     950        0         0     4000  140000
   5  236000  264000  reverse     870        0         0     4000  164000
   6  282000  384000  forward    1000        0      2400     6000  186000

Turning Glass: 288000 samples, 24000 Hz, 16 bits, 2 channels
$ groove montage turning.flac > again.json
```

The last command gets the list back out of the finished file. **Preview WAV** in the page gives you the 16-bit mix of the two channels you hear.

## Write a list by hand

```json
{
  "version": 1,
  "title": "Short echo",
  "rate": 24000,
  "samples": 384000,
  "region": {"start": 0, "end": 96000},
  "cuts": [
    {"start": 0, "end": 48000, "fade_in": 480},
    {"start": 24000, "end": 48000, "reverse": true, "join": 1200, "gain": 650, "fade_out": 2400}
  ]
}
```

| Field | Meaning |
| --- | --- |
| `rate`, `samples` | Have to match the recording. There is nothing else that ties a list to it, so keep them together. |
| `region` | The part of the recording that the studio page contains |
| `start`, `end` | Samples of the recording, also for clips that play backwards |
| `gain` | From 0 to 1000, which is the original level and the default |
| `fade_in`, `fade_out` | Lengths in samples, in the order you hear them |
| `join` | How many samples overlap with the clip before |

In a crossfade the two clips always add up to one: over three samples the new clip has a quarter, a half and three quarters of the sum. No more than two clips can sound at once. Samples are rounded once, after gain, fades and crossfade, and halves go away from zero. The browser and the program use the same code for this.

`groove montage song.wav list.json --slice 0:01 0:08` prints a new list for that part of the mix. It refuses to cut inside a fade, since that would change the sound.

## Limits

A list has up to 256 clips and makes up to four million samples per channel, which is 90 seconds at 44.1 kHz. The part it uses may have sixteen million samples in all channels together, and a studio page four million. For anything longer, use [`join`](cutting.md) or [an album](albums.md).
