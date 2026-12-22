# Groove

A lossless audio workstation written in [Blood](https://github.com/AfkaraLP/transfusion). Encode and decode native FLAC, edit a recording down to individual samples, check a performance against a score or assemble a whole album. Groove exports interactive pages that open directly in a browser. The montage editor includes a WebAssembly build of the same Blood mixer that renders your master.

| Start here | What you can do |
| --- | --- |
| [Turning Glass](docs/montage.md) | Reorder six clips from an original instrumental, audition crossfades and save a new edit list. |
| [Cairn and Foxglove](docs/practice.md) | Hear two strings go out of tune, compare harmonics and review a solo recording. |
| [Herbarium](docs/albums.md) | Build a three-movement album with named tracks, browse its levels and recover separate FLACs. |
| [Command reference](#commands) | Find the format, measurement and recovery tools. |

## Install

Install [mise](https://mise.jdx.dev/), review [mise.toml](mise.toml) and run these commands from the repository root. Mise builds the pinned Transfusion interpreter once. Groove needs no external audio library to run.

```sh
mise trust
mise install
mise run test
mkdir -p build
```

All examples use fresh output names. Groove refuses to replace an existing recording. Keep your own masters outside `build/`, where the integration checks create temporary files.

## Hear the difference

```sh
mise run run -- demo build/citrus.wav
mise run run -- encode build/citrus.wav build/citrus.flac --tag "TITLE=Citrus FM" --seek 48000
mise run run -- compare build/citrus.wav build/citrus.flac
mise run editor -- build/citrus.flac build/studio.html --edit examples/turning.json
```

Open `build/studio.html` in a recent browser with WebAssembly enabled. The top transport plays the original sixteen seconds of Citrus FM. **Play mix** below it plays the twelve-second variation. Pick clip 02 and toggle Reverse. Use Undo to hear it the other way round. Download your JSON with **Save list** before closing the page.

```sh
mise run run -- montage build/citrus.flac examples/turning.json build/turning.flac
mise run run -- study build/turning.flac build/review.html --review
```

Substitute your saved list for `examples/turning.json` to render your own changes. The [editor walkthrough](docs/montage.md) shows how to trim and split without altering the surviving samples. The browser uses a 16-bit listening copy of the selected channels. Use the original source for a native render at full precision. Treat the HTML as a copy of the selected audio when sharing it.

## Tune an instrument

```sh
mise run run -- duet examples/cairn.duet build/cairn.wav --voice wire
mise run run -- coach examples/cairn.duet build/cairn.wav --partials
mise run run -- study build/cairn.wav build/cairn.html --title Cairn --score examples/cairn.duet --map 1 --tune --columns 252
```

Cairn opens with six plucked strings. The guide is on the left. The first two notes on the right produce almost the same beat rate against the guide, but one is flat and the other sharp. Open the [rehearsal study](docs/releases/v0.27.0.md) to compare them. For your own music, use [pitch](docs/releases/v0.11.0.md) on a solo line or [spectrum](docs/releases/v0.10.0.md) on a chord.

## Edit longer recordings

Sample and channel numbers start at zero. Each range includes its start and excludes its end. Positions count samples per channel. Cuts accept clock positions like `0:02.500` and the word `end`. The decode command takes decimal samples.

```sh
mise run run -- cut build/citrus.flac build/hook.flac 0:02 0:06
mise run run -- plan build/hook.flac 0 end build/citrus.wav 0:12 end
mise run run -- assemble build/remix.flac build/hook.flac 0 end build/citrus.wav 0:12 end
mise run run -- decode build/remix.flac build/remix.wav
```

[Cut and assemble](docs/releases/v0.6.0.md) can reuse complete FLAC subframes. They re-encode boundary samples without changing their values. Keep sample rates, precision and speaker layouts identical across inputs. These are hard cuts. Listen for discontinuities. The first source supplies descriptive comments. Groove discards cues and pictures and rebuilds the seek table.

To [synchronize two recordings](docs/releases/v0.28.0.md), try `mise run run -- align room.flac camera.wav --checks 4`. Look for a distinct delay and consistent polarity. The stereo command pairs their overlapping channels. Use an explicit `--shift 0` for two sources that already share a clock.

## Check and deliver

- [Verify a recording](docs/releases/v0.18.0.md) to check frames, seek targets and metadata. If a file is damaged, start with [salvage-plan](docs/releases/v0.22.0.md). If a second copy survives, [reconcile](docs/releases/v0.23.0.md) can recover complementary gaps.
- [Measure loudness](docs/releases/v0.20.0.md) and [preview a delivery level](docs/releases/v0.21.0.md) before applying gain. An exported [review page](docs/releases/v0.24.0.md) includes a gain audition and downloadable timeline. Normalizing a file changes sample values.
- [Organize comments](docs/releases/v0.14.0.md), [attach artwork](docs/releases/v0.15.0.md) and [mark tracks](docs/releases/v0.16.0.md). The [splitter](docs/releases/v0.17.0.md) and the listening room use the same gap rules.

## Commands

Use `mise run run -- --help` for the complete list or `mise run run -- help encode` for one command. Run `mise run editor -- INPUT OUTPUT.html` to compile the browser module and package an editor.

| Command | Use |
| --- | --- |
| `info` | Read [FLAC metadata](https://www.rfc-editor.org/rfc/rfc9639.html#section-8) or PCM container fields. Block offsets are absolute, seek offsets relative to the first audio frame. |
| `tags`, `tag-plan`, `tag` | Read, preview and save native FLAC comments in a new file. |
| `pictures`, `extract-art`, `art` | Inspect, extract, replace and remove embedded artwork. |
| `verify` | Reconstruct the full FLAC stream and check frame CRCs, seek targets, cue ranges and padding. |
| `salvage-plan`, `salvage` | Map damage and rebuild an indexed FLAC from validated frames. |
| `reconcile-plan`, `reconcile` | Repair one FLAC from another copy after checking all shared audio. |
| `cues`, `cue` | Read and revise native cue sheets using CD frames or sample positions. |
| `album-plan`, `album` | Preview a manifest and author a single FLAC with indexed tracks. |
| `split` | Preview or export individual FLAC tracks from an embedded cue sheet. |
| `frames` | List packet sizes, byte positions, sample ranges and stereo assignments after CRC and sequence checks. |
| `inspect`, `stats` | [Decode the predictors](docs/releases/v0.2.0.md) or account for all storage bits. |
| `locate`, `reindex` | [Find a sample or rebuild the index](docs/releases/v0.5.0.md) without rewriting coded audio. A zero interval removes seek points. |
| `encode` | [Compress integer PCM](docs/releases/v0.3.0.md) with repeated tags and optional [linear prediction and partition search](docs/releases/v0.4.0.md). |
| `decode` | Export a WAVE file, optionally specifying a start and exclusive end in samples. |
| `compare` | [Check exact PCM](docs/releases/v0.7.0.md). Exit 0 means equal, 1 means different and 2 means invalid input. |
| `headroom`, `normalize-plan`, `normalize` | Analyze intersample peaks and apply a measured programme gain. |
| `loudness` | Measure integrated, momentary and short-term levels, loudness range and sample peaks. |
| `measure`, `marks` | [Check levels and find takes](docs/releases/v0.8.0.md). Add `--json` for machine-readable results. |
| `spectrum` | Analyze a sample range or export linear amplitudes and interpolated peaks with `--json`. |
| `pitch` | Measure tuning and steadiness of one voice or export the whole contour with `--json`. |
| `exercise`, `duet`, `coach` | Read a tuning exercise, render guide and performance, or review a take. |
| `plan`, `cut`, `assemble` | Preview a timeline or join compatible passages from WAVE and FLAC. |
| `align`, `solo`, `stereo` | Measure offsets, extract a channel or pair synchronized channels across two sources. |
| `montage-plan`, `montage` | Preview an edit list or render a full-depth performance with envelopes and dissolves. |
| `montage-show`, `montage-slice` | Recover decisions from an existing master or trim a list on its output clock. |
| `demo`, `study`, `editor` | Render an instrumental or make an offline [listening room](docs/releases/v0.9.0.md), [spectrogram](docs/releases/v0.12.0.md) or [montage studio](docs/releases/v0.26.0.md). |

## Boundaries

Groove handles a constant audio format throughout each recording. RIFF inputs use integer PCM in 8-, 16-, 24- or 32-bit containers with up to eight channels, including [extensible WAVE](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ksmedia/ns-ksmedia-waveformatextensible) files with a smaller valid precision. Ogg FLAC, floating-point WAVE, RF64 and trailing tags are outside this reader.

The encoder writes frame checksums and leaves the [optional PCM digest](https://www.rfc-editor.org/rfc/rfc9639.html#section-8.2) unset. Reference flac will warn. Groove displays existing MD5 values without checking them. Compare recordings to verify their samples directly. A range decode checks the selected region from its seek anchor. A full decode checks the complete sequence.

Use regular files. Streaming paths cap metadata at 256 MiB and expect frame boundaries within 16 MiB. WAVE output is limited by the 32-bit RIFF size field. Leave room beside the destination for temporary frame and output files during publication.

## Independent checks

Run `mise run test` for the Blood suite. For the full set of interoperability and browser checks install the reference `flac` and `metaflac` utilities, FFmpeg and Chromium. Run `mise run test-all` to execute each check in order. The browser checks use temporary profiles and local pages.

You can also run individual tasks. `mise run oracle` compares the file inventory against reference metadata and encoder analysis. `mise run test-encode` compares decoded PCM with two external decoders. `mise run test-editor` compares a real WebAssembly preview with the native master. `mise run test-rehearsal` measures six open strings independently. See [mise.toml](mise.toml) for the complete set.
