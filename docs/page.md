# Look inside a file

[The page](https://onenoted.github.io/blood-groove/) opens FLAC and WAV recordings of up to 1 GB. It reads them in your browser with the same code as the program and sends them nowhere. A stereo song of three minutes takes about a second.

## The picture

Time runs from left to right and frequency from bottom to top. A color says how strong a frequency is at that moment, from −90 dB in dark blue to full scale in pale yellow. All channels are mixed for the picture.

**Log** gives every octave the same height, which suits music. **Linear** gives every hertz the same height, which shows the upper edge best. Point at the picture to read the note, the frequency, the level and the time.

Drag across the picture to choose a passage, and drag its edges to correct it, or write the times into **From** and **To**. **Zoom in** draws the passage again with more detail. A click moves the playhead, the space bar plays and stops, and Escape gives the passage up. When the picture has the focus, the arrow keys move by a tenth of a second, or by one sample with Shift.

Each column of the picture is one window of about 50 milliseconds. In a recording of an hour there is more sound between two columns than in them, so zoom in before you decide that something isn't there.

## The bars

A FLAC file is a row of frames, and each bar is one of them. Its height is the number of bits it needs for each sample: silence is flat and noise is tall. With a passage chosen, mint bars are frames that a saved file copies as they are. Orange bars are frames that the cut goes through. Those are coded again, which loses nothing.

## The numbers

| Name | Meaning |
| --- | --- |
| Audio checksum | Whether the decoded sound has the MD5 digest that the encoder stored. "Not stored" means the encoder left it out. |
| Frames | Every frame carries two checksums, and all of them were checked. |
| Size | The size of the file next to a WAV of the same sound. |
| Sound up to | The highest frequency whose average level is above −110 dB, and the highest one that the sample rate can hold. |
| Bits in use | A file of 24 bits that only uses 16 was made from 16 bits. |
| Loudness | The integrated loudness after ITU-R BS.1770, as in EBU R 128. |
| Highest peak | The highest sample of any channel. |
| Written by | The name of the encoder. |

## Was it an MP3?

A FLAC file can be made from anything, also from an MP3. It is lossless then as well: it keeps exactly what the MP3 left. No checksum can tell you. The picture often can, since an encoder throws away the highest frequencies first.

| Encoder setting of the MP3 | Where the sound usually ends |
| --- | --- |
| 128 kbit/s | 16 to 17 kHz |
| 192 kbit/s | 18 to 19 kHz |
| 320 kbit/s | near 20 kHz |

Choose **Linear** and look at the upper edge. A straight horizontal line, with nothing above it from beginning to end, is typical of an MP3 or an AAC. An edge that moves with the music is not. Still, it is a hint and not proof. Old tapes, quiet recordings and some studio equipment have nothing up there either, and there are encoders that keep everything up to 22 kHz.

In the terminal, `groove spectrum` lists the strongest frequencies of any part, and `--json` gives the level of every one.

## Save

**Save FLAC** writes the passage, or the whole recording if you chose none. The tags come along, but cue sheets and pictures don't. From a WAV you get a new FLAC, so the page is also a converter. **Save WAV** goes the other way. The files are the same, byte for byte, as those of `groove cut` and `groove decode`.

## What it doesn't open

MP3, AAC, Ogg (also FLAC inside Ogg) and WAV with floating-point samples. An ID3 tag around a FLAC file is skipped by the page, while the program refuses the file. A damaged file is shown up to the damage. [Repair a recording](repair.md) tells you how to save the rest.

## A page to keep

The program writes pages of its own. This one holds the song, its spectrogram, its levels and its frames, and opens without a network:

```console
$ groove demo song.wav
$ groove study song.wav song.html --map mid
```

`--range` chooses a part, since a page holds four million samples at most, 45 seconds of stereo at 44.1 kHz. `--art 0` shows the first picture of the file, `--tracks` its cue sheet and `--review` its loudness. Whoever gets the page gets the recording.
