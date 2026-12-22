# Groove

A lossless audio workstation in [Blood](https://github.com/AfkaraLP/transfusion). Encode and decode native FLAC, join sample ranges from different recordings, compare integer samples and export a listening room that opens directly in a browser. The codec, editor, synthesizer and measurements run offline in Blood. The listening page uses browser audio and canvas.

## Listen to Citrus FM

Install [mise](https://mise.jdx.dev/), review [mise.toml](mise.toml) and run these commands from the repository root. Mise builds the pinned Transfusion interpreter once. The application needs no external audio library.

```sh
mise trust
mise install
mise run test
mkdir -p build
mise run run -- demo build/citrus.wav
mise run run -- encode build/citrus.wav build/citrus.flac --tag "TITLE=Citrus FM" --seek 48000
mise run run -- study build/citrus.flac build/citrus.html
```

Open `build/citrus.html` in a browser. Press Space, drag across a phrase and press L to loop it. Inspect the coded channels under the playhead. The [listening room](docs/releases/v0.9.0.md) includes the waveform, sample levels and a 16-bit listening copy. Treat the HTML as a copy of the recording when sharing it. Use `--bars 1` on the demo command for a quick two-second mix or `--stem bass` to solo a part.

## Edit the recording

All sample positions are zero-based per channel. A range includes its start and excludes its end. The editor also accepts clock positions like `0:02.500` and the word `end` for the end of the source. Pick a fresh output name each time. These examples use the eight-bar mix.

```sh
mise run run -- compare build/citrus.wav build/citrus.flac
mise run run -- measure build/citrus.flac --range 0:02 0:04
mise run run -- cut build/citrus.flac build/hook.flac 0:02 0:06
mise run run -- plan build/hook.flac 0 end build/citrus.wav 0:12 end
mise run run -- assemble build/remix.flac build/hook.flac 0 end build/citrus.wav 0:12 end
mise run run -- decode build/remix.flac build/remix.wav
```

[Cut and assemble](docs/releases/v0.6.0.md) preserve complete FLAC subframe payloads where possible and encode boundary samples without changing their values. All sources must agree in sample rate, precision and speaker layout. These are hard cuts. Listen for discontinuities. The first source supplies descriptive comments. The editor discards other FLAC metadata, including cues and pictures, and rebuilds the seek table.

## Inspect a chord

Run `mise run run -- spectrum build/citrus.flac --range 0 0:01` to find the strongest frequencies in the first second. Try `--channel side` to measure differences between the channels. The [spectrum guide](docs/releases/v0.10.0.md) explains the amplitude scale and tuning estimates.

## Tune a single instrument

Render a solo with `mise run run -- demo build/bass.wav --bars 2 --stem bass`, then run `mise run run -- pitch build/bass.wav --low 45 --high 250`. The [tuner guide](docs/releases/v0.11.0.md) covers quiet passages, vibrato and uncertain estimates.

Add `--map 0` to a study for an [interactive spectrogram](docs/releases/v0.12.0.md). Add `--tune` on a solo line to select and loop individual notes.

## Practice with Foxglove

[Foxglove](docs/releases/v0.13.0.md) pairs an equal-tempered guide with a deliberately detuned reed. [Render the score](docs/practice.md), listen for the five tuning slips and check your own performance.

## Revise album credits

Preview a new field with `mise run run -- tag-plan build/citrus.flac --set ALBUM=Studies`. See [tag editing](docs/releases/v0.14.0.md) for ordered credits, JSON backups and padding.

Use [artwork commands](docs/releases/v0.15.0.md) to add a PNG or JPEG sleeve and `study --art 0` to include the first embedded image.

Use the [Foxglove cue sheet](examples/foxglove.cue) to [mark tracks](docs/releases/v0.16.0.md) in one recording and inspect pre-gaps and index points.

The [album splitter](docs/releases/v0.17.0.md) uses the same range decisions as the `study --tracks` navigator. Supply [track credits](examples/foxglove.json) for named chapters and independent FLAC outputs.

Use [verify](docs/releases/v0.18.0.md) to check complete recordings, then inspect selected frames with `--range START END`.

## Author a continuous album

Build [Herbarium](docs/albums.md) from three original reed studies. The [album commands](docs/releases/v0.19.0.md) place silence, reuse compressed audio and store named track boundaries inside one FLAC.

## Measure loudness

Run `mise run run -- loudness build/citrus.flac --timeline` to follow a mix in 100 ms steps. The [meter guide](docs/releases/v0.20.0.md) covers the gates, post-roll, speaker weighting and unavailable readings.

## Set a delivery level

[Preview a linked gain](docs/releases/v0.21.0.md) with `mise run run -- normalize-plan build/citrus.flac --target -16`. Use `normalize` with a fresh FLAC path to render a level-adjusted copy. This changes sample values.

## Recover an audio timeline

[Map damaged frames](docs/releases/v0.22.0.md) with `mise run run -- salvage-plan damaged.flac`. Exporting a file with missing audio requires a separate silence budget. Recovery keeps the original file intact.

If a second copy survives, [reconcile the two recordings](docs/releases/v0.23.0.md) to restore complementary gaps. Groove compares all overlapping audio and refuses conflicting samples.

## Review the master

Use `study --review` to [compare listening levels](docs/releases/v0.24.0.md), select loud passages or repaired sections and export CSV. Add `--tracks` for chapter readings. For the complete example, follow the [Herbarium walkthrough](docs/albums.md).

**Rearrange a take** with [Turning Glass](docs/releases/v0.25.0.md). Run `mise run run -- montage build/citrus.wav examples/turning.json build/turning.flac` on the full demo. `montage-plan SOURCE EDIT.json` previews timing. `montage-show INPUT.flac` recovers the edit list.

**Open the [offline editor](docs/releases/v0.26.0.md)** with `mise run editor -- build/citrus.wav build/studio.html --edit examples/turning.json`. The file includes the mixer. Save the list before closing and render that JSON against your original source for a full-precision master.

**Practice with [Cairn](docs/releases/v0.27.0.md)**, a fifteen-second original for paired plucked strings. See the [score guide](docs/practice.md) for a playable tuning study, harmonic readouts and a way to check a recording of your own.

**[Align two takes](docs/releases/v0.28.0.md)** with `align REFERENCE TAKE --checks 4`. Export matched channels with `stereo` or extract a single channel with `solo`.

## Commands

Use `mise run run -- --help` for the full syntax.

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
| `demo`, `study` | Render the original instrumental or make an offline listening page for another recording. |

## Boundaries

Groove handles a constant audio format throughout each recording. RIFF inputs use integer PCM in 8-, 16-, 24- or 32-bit containers with up to eight channels, including [extensible WAVE](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ksmedia/ns-ksmedia-waveformatextensible) files with a smaller valid precision. Ogg FLAC, floating-point WAVE, RF64 and trailing tags are outside this reader.

The encoder writes frame checksums and leaves the [optional PCM digest](https://www.rfc-editor.org/rfc/rfc9639.html#section-8.2) unset. Reference flac will warn. Groove displays existing MD5 values without checking them. Compare recordings to verify their samples directly. A range decode checks the selected region from its seek anchor. A full decode checks the complete sequence.

Use regular files. Streaming paths cap metadata at 256 MiB and expect frame boundaries within 16 MiB. WAVE output is limited by the 32-bit RIFF size field. Leave room beside the destination for temporary frame and output files during publication.

## Independent checks

The integration tasks use the reference `flac` and `metaflac` utilities, FFmpeg and an isolated headless Chromium for the listening page. They create fixtures under `build/`.

```sh
mise run oracle
mise run test-decode
mise run test-encode
mise run test-models
mise run test-seek
mise run test-edits
mise run test-stream
mise run test-measure
mise run test-demo
mise run test-study
mise run test-spectrum
mise run test-tuner
mise run test-map
mise run test-practice
mise run test-metadata
mise run test-art
mise run test-cues
mise run test-split
mise run test-audit
mise run test-album
mise run test-loudness
mise run test-gain
mise run test-salvage
mise run test-reconcile
mise run test-review
```
