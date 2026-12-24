# Guides

| Guide | What it covers |
| --- | --- |
| [Look inside a file](page.md) | The [page in your browser](https://onenoted.github.io/blood-groove/): what the numbers mean, and how to spot an MP3 that was turned into a FLAC |
| [Convert and inspect](files.md) | WAV to FLAC and back, tests for equality, frames, bits and seek points |
| [Cut and join](cutting.md) | Passages by the sample, without coding the frames inside them again |
| [Rearrange a recording](montage.md) | Clips with fades, gains, crossfades and reversed playback, in the studio page and in a list |
| [Make an album](albums.md) | One FLAC with named tracks from many recordings, and single tracks from an album |
| [Tags, pictures and cue sheets](tags.md) | Changes to the metadata that leave the audio alone |
| [Levels and loudness](loudness.md) | Peaks, silence, LUFS, and a new level for a recording |
| [Spectrum and pitch](pitch.md) | The strongest frequencies of a chord, and the tuning of a single voice |
| [Practice with a score](practice.md) | Short scores in a text file, and which notes of a take are out of tune |
| [Repair a recording](repair.md) | Damaged files, with and without a second copy |
| [Line up two recordings](sync.md) | The delay between a camera and a recorder |

## Before you start

The guides call the program `groove`. Take it from the [latest release](https://github.com/OneNoted/blood-groove/releases/latest) or [build it](../README.md#install), and put its folder on your `PATH`. Every guide starts from nothing: the demo recordings come out of the program itself, and the scores and lists are in [examples](../examples). In a clone, this gives you a folder to try things in:

```sh
mkdir -p build && blood build -o build/groove
export PATH="$PWD/build:$PATH"
mkdir build/try && cp -r examples build/try/ && cd build/try
```

## What holds for every command

- Groove never replaces a file. Choose a new name each time.
- A command with `-o` only shows its plan until you name the output file.
- A position is a sample number, counted from 0 for each channel, or a time with a colon, such as `0:07.5` or `1:02:07.5`. The word `end` is the end of the recording. A range includes its start and excludes its end.
- Channels are counted from 0, so 0 is left and 1 is right.
- Lengths, such as `--seek` and `--hold`, are samples or times as well.
- `--json` prints the same facts for scripts.
- The exit status is 0, or 1 when `compare` finds a difference, or 2 when something went wrong.
