# Groove

A lossless audio workstation for FLAC and WAV: see the spectrogram of a recording, check every frame, and cut, join, repair and tag it without changing a sample.

[Try it in your browser](https://onenoted.github.io/blood-groove/) | [Guides](docs/README.md) | [Releases](https://github.com/OneNoted/blood-groove/releases)

[![CI](https://github.com/OneNoted/blood-groove/actions/workflows/ci.yml/badge.svg)](https://github.com/OneNoted/blood-groove/actions/workflows/ci.yml)

[![The page of Groove: the spectrogram of a song from dark blue to yellow, with a passage of four seconds chosen. Under it, the frames of the FLAC file as a row of bars](docs/images/page.webp)](https://onenoted.github.io/blood-groove/)

## What you can do with it

- **Look inside a FLAC file.** Drop one on [the page](https://onenoted.github.io/blood-groove/). You see its spectrogram, whether its checksums match, and [where an MP3 left a gap](docs/page.md#was-it-an-mp3). The file stays on your computer.
- **Cut and join without coding again.** `groove cut` and [`groove join`](docs/cutting.md) copy whole FLAC frames and only code the ones at the edges. The page does the same with **Save FLAC**.
- **Repair a damaged recording.** [`groove salvage`](docs/repair.md) keeps every intact frame, and `groove reconcile` makes one good file out of two damaged copies.
- **Rearrange a song.** The [studio](https://onenoted.github.io/blood-groove/studio/) is one HTML file with your recording and a mixer inside. [`groove montage`](docs/montage.md) renders the result.
- **Check your tuning.** [`groove coach`](docs/practice.md) compares a take with a score and says how many cents each note is off. The [practice page](https://onenoted.github.io/blood-groove/practice/) lets you hear it.
- **Finish an album.** [Tracks in one file](docs/albums.md), [tags, covers and cue sheets](docs/tags.md), and [loudness after EBU R 128](docs/loudness.md).

## Install

To look at a file or cut it, [open the page](https://onenoted.github.io/blood-groove/). There is nothing to install.

For everything else, take the program from the [latest release](https://github.com/OneNoted/blood-groove/releases/latest): `groove-linux-x86_64.tar.gz`, `groove-linux-arm64.tar.gz` or `groove-macos-arm64.tar.gz`. It is one file and needs no audio library.

```sh
tar xzf groove-linux-x86_64.tar.gz
groove/groove --help
```

Or build it with Clang and [Blood](https://blood-lang.org):

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh && sh install.sh
export PATH="$HOME/.blood/bin:$PATH"
git clone https://github.com/OneNoted/blood-groove
cd blood-groove
mkdir -p build && blood build -o build/groove
export PATH="$PWD/build:$PATH"
```

## A first session

Groove brings a song of sixteen seconds, so you need no recording to begin with.

```console
$ groove demo song.wav
$ groove encode song.wav song.flac --tag "TITLE=Citrus FM"
$ groove cut song.flac hook.flac 0:02 0:06
96000 samples, 23 frames copied unchanged, 2 coded anew
$ groove verify hook.flac
Every frame is intact: 96000 samples, 24000 Hz, 16 bits, 2 channels
25 frames of 640 to 4096 samples and 1119 to 10832 bytes
1 seek point, 0 cue tracks, 0 pictures
The audio matches its MD5 digest.
$ groove join hook.flac song.wav@0:12-end -o remix.flac
192000 samples, 25 frames copied unchanged, 24 coded anew
$ groove loudness remix.flac
Measure         Value
Integrated      -19.04 LUFS
Range           4.01 LU, -22.41 to -18.40 LUFS
Loudest 400 ms  -15.29 LUFS
Loudest 3 s     -18.31 LUFS
Sample peak     -3.13 dBFS
Gate            -29.32 LUFS, 72 of 77 blocks above it
```

`groove study song.flac song.html --map mid` writes a page with the song, its spectrogram and its levels, which opens without a network.

`groove --help` lists all 33 commands. Groove never replaces a file, and commands with `-o` only show their plan until you name an output.

## How it works

FLAC predicts every sample from the ones before it and stores what is left over. Groove has its own encoder and decoder for this. It keeps the position and the checksums of every frame, and that is what makes cutting without coding and repairing possible.

| Folder | What is in it |
| --- | --- |
| [sound/codec](sound/codec) | FLAC frames: bits, checksums, prediction, Rice codes |
| [sound/tape](sound/tape), [sound/edit](sound/edit), [sound/mix](sound/mix) | Reading and writing recordings, cuts, montages |
| [sound/level](sound/level), [sound/tone](sound/tone), [sound/score](sound/score) | Loudness, spectra, pitch, practice |
| [sound/rescue](sound/rescue), [sound/meta](sound/meta), [sound/album](sound/album) | Repair, tags and pictures, albums |
| [cli](cli) | The command line |
| [viewer](viewer), [mixer](mixer) | The same library as WebAssembly, for the page and for the studio |
| [site](site), [studio](studio) | The pages |

It is written in Blood, where a function that touches files has to declare it. The decoder, the meters and the mixer declare nothing: they turn bytes into numbers. So the page runs the code of the program unchanged, and a passage saved in the browser is the same file, byte for byte, as the one that `groove cut` writes.

`mise run test` runs the tests in Blood, which also go through every session in this README and the guides and compare what is printed. `mise run oracle` compares Groove with `flac`, `metaflac` and FFmpeg, and `mise run site-test` uses the page in Chromium.

## Limits

- Groove reads native FLAC and WAV with whole numbers, up to 32 bits and eight channels. It refuses MP3, Ogg and WAV with floating point.
- It works on one thread. On a stereo song of 192 seconds, encoding took 1.6 s where `flac -8` took 0.7 s, and the files were equally large.
- It doesn't record, and it has no effects.
- Blood is pre-alpha and changes from week to week. Keep your originals.

## More

- [Guides by topic](docs/README.md) and the [changelog](CHANGELOG.md)
- [Soundloom](https://github.com/OneNoted/blood-soundloom) turns scores written as text into audio, and [Optic](https://github.com/OneNoted/blood-optic) edits photos in the browser.
- Groove is one of [24 projects in Blood](https://github.com/OneNoted/blood-transfusions-boogaloo).
