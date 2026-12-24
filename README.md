# Groove

A lossless audio workstation written in [Blood](https://github.com/anomalyco/blood). Encode and decode native FLAC, edit a recording down to individual samples, check a performance against a score or assemble a whole album. Groove exports interactive pages that open directly in a browser. The montage editor includes a WebAssembly build of the same Blood mixer that renders your master.

| Start here | What you can do |
| --- | --- |
| [Turning Glass](docs/montage.md) | Reorder six clips from an original instrumental, audition crossfades and save a new edit list. |
| [Cairn and Foxglove](docs/practice.md) | Hear two strings go out of tune, compare harmonics and review a solo recording. |
| [Herbarium](docs/albums.md) | Build a three-movement album with named tracks, browse its levels and recover separate FLACs. |
| [Command reference](#commands) | Find the format, measurement and recovery tools. |

## Install

Install [Blood](https://github.com/anomalyco/blood) and run these commands from the repository root. Groove needs no other package and no audio library.

```sh
mkdir -p build
blood build -o build/groove
```

All examples use fresh output names. Groove refuses to replace an existing file.

## Hear the difference

```sh
build/groove demo build/citrus.wav
build/groove encode build/citrus.wav build/citrus.flac --tag "TITLE=Citrus FM" --seek 48000
build/groove compare build/citrus.wav build/citrus.flac
build/groove editor build/citrus.flac build/studio.html --edit examples/turning.json
```

Open `build/studio.html` in a recent browser with WebAssembly enabled. The top transport plays the original sixteen seconds of Citrus FM. **Play mix** below it plays the twelve-second variation. Pick clip 02 and toggle Reverse. Use Undo to hear it the other way round. Download your JSON with **Save list** before closing the page.

```sh
build/groove montage build/citrus.flac examples/turning.json -o build/turning.flac
build/groove study build/turning.flac build/review.html --review
```

Substitute your saved list for `examples/turning.json` to render your own changes. The [editor walkthrough](docs/montage.md) shows how to trim and split without altering the surviving samples. The browser uses a 16-bit listening copy of the selected channels. Use the original source for a native render at full precision. Treat the HTML as a copy of the selected audio when sharing it.

## Tune an instrument

```sh
build/groove duet examples/cairn.duet -o build/cairn.wav --voice wire
build/groove coach examples/cairn.duet build/cairn.wav --partials
build/groove study build/cairn.wav build/cairn.html --title Cairn --score examples/cairn.duet --map 1 --tune --columns 252
```

Cairn opens with six plucked strings. The guide is on the left. The first two notes on the right produce almost the same beat rate against the guide, but one is flat and the other sharp. Open the [rehearsal study](docs/releases/v0.27.0.md) to compare them. For your own music, use [pitch](docs/releases/v0.11.0.md) on a solo line or [spectrum](docs/releases/v0.10.0.md) on a chord.

## Edit longer recordings

Sample and channel numbers start at zero. Each range includes its start and excludes its end. Positions count samples per channel. Every command also accepts clock positions like `0:02.500` and the word `end`.

```sh
build/groove cut build/citrus.flac build/hook.flac 0:02 0:06
build/groove join build/hook.flac build/citrus.wav@0:12-end
build/groove join build/hook.flac build/citrus.wav@0:12-end -o build/remix.flac
build/groove decode build/remix.flac build/remix.wav
```

`cut` and `join` copy complete FLAC frames. They re-encode boundary samples without changing their values. Keep sample rates, precision and speaker layouts identical across inputs. These are hard cuts. Listen for discontinuities. The first source supplies descriptive comments. Groove discards cues and pictures and rebuilds the seek table.

To [synchronize two recordings](docs/releases/v0.28.0.md), try `build/groove align room.flac camera.wav --checks 4`. Look for a distinct delay and consistent polarity. Add `-o pair.flac` to pair their overlapping channels. Use an explicit `--shift 0` for two sources that already share a clock.

## Check and deliver

- [Verify a recording](docs/releases/v0.18.0.md) to check frames, seek targets and metadata. If a file is damaged, start with [salvage](docs/releases/v0.22.0.md). If a second copy survives, [reconcile](docs/releases/v0.23.0.md) can recover complementary gaps.
- [Measure loudness](docs/releases/v0.20.0.md) and [preview a delivery level](docs/releases/v0.21.0.md) before applying gain. An exported [review page](docs/releases/v0.24.0.md) includes a gain audition and downloadable timeline. Normalizing a file changes sample values.
- [Organize comments](docs/releases/v0.14.0.md), [attach artwork](docs/releases/v0.15.0.md) and [mark tracks](docs/releases/v0.16.0.md). The [splitter](docs/releases/v0.17.0.md) and the listening room use the same gap rules.

## Commands

Use `build/groove --help` for the complete list or `build/groove encode --help` for one command. Commands with `-o` only show their plan until you name an output file.

| Command | Use |
| --- | --- |
| `info` | Read [FLAC metadata](https://www.rfc-editor.org/rfc/rfc9639.html#section-8) or PCM container fields. Block offsets are absolute, seek offsets relative to the first audio frame. |
| `tags` | Read, preview and save native FLAC comments in a new file. |
| `art` | Inspect, extract, replace and remove embedded artwork. |
| `verify` | Decode the full FLAC stream and check frame CRCs, the MD5 digest, seek targets, cue ranges and padding. |
| `salvage` | Map damage and rebuild an indexed FLAC from validated frames. |
| `reconcile` | Repair one FLAC from another copy after checking all shared audio. |
| `cues` | Read and revise native cue sheets using CD frames or sample positions. |
| `album` | Preview a manifest and author a single FLAC with indexed tracks. |
| `split` | Preview or export individual FLAC tracks from an embedded cue sheet. |
| `frames`, `stats` | List frame sizes, byte positions and stereo coding, with `--models` also the [predictors](docs/releases/v0.2.0.md), or account for all storage bits. |
| `locate`, `reindex` | [Find a sample or rebuild the index](docs/releases/v0.5.0.md) without rewriting coded audio. A zero interval removes seek points. |
| `encode` | [Compress integer PCM](docs/releases/v0.3.0.md) with repeated tags and optional [linear prediction and partition search](docs/releases/v0.4.0.md). |
| `decode` | Export a WAVE file, or a part of it with `--range START END`. |
| `compare` | [Check exact PCM](docs/releases/v0.7.0.md). Exit 0 means equal, 1 means different and 2 means invalid input. |
| `headroom`, `normalize` | Analyze intersample peaks and apply a measured programme gain. |
| `loudness` | Measure integrated, momentary and short-term levels, loudness range and sample peaks. |
| `measure`, `marks` | [Check levels and find takes](docs/releases/v0.8.0.md). Add `--json` for machine-readable results. |
| `spectrum` | Analyze a sample range or export linear amplitudes and interpolated peaks with `--json`. |
| `pitch` | Measure tuning and steadiness of one voice or export the whole contour with `--json`. |
| `duet`, `coach` | Read a tuning exercise, render guide and performance, or review a take. |
| `cut`, `join` | Preview a timeline or join compatible passages from WAVE and FLAC. |
| `align`, `solo` | Measure offsets and pair synchronized channels across two sources, or extract one channel. |
| `montage` | Preview or render an edit list with envelopes and dissolves, recover the list of an existing master or trim a list on its output clock with `--slice`. |
| `demo`, `study`, `editor` | Render an instrumental or make an offline [listening room](docs/releases/v0.9.0.md), [spectrogram](docs/releases/v0.12.0.md) or [montage studio](docs/releases/v0.26.0.md). |

## Boundaries

Groove handles a constant audio format throughout each recording. RIFF inputs use integer PCM in 8-, 16-, 24- or 32-bit containers with up to eight channels, including [extensible WAVE](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ksmedia/ns-ksmedia-waveformatextensible) files with a smaller valid precision. Ogg FLAC, floating-point WAVE, RF64 and trailing tags are outside this reader.

The encoder writes frame checksums and the [MD5 digest](https://www.rfc-editor.org/rfc/rfc9639.html#section-8.2) of the audio. `verify` and a full decode check it. A range decode checks the selected region from its seek anchor. A full decode checks the complete sequence.

Use regular files, Groove maps them into memory. WAVE output is limited by the 32-bit RIFF size field. Leave room beside the destination for the temporary file that becomes the output.

## Independent checks

Run `blood test` for the Blood suite. `mise run oracle` compares Groove with the reference `flac` and `metaflac`, with FFmpeg and with exact arithmetic in Python, and uses the exported pages in Chromium, where the WebAssembly preview has to match the native master sample by sample. See [tests/oracle](tests/oracle) and [mise.toml](mise.toml).
