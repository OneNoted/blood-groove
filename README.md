# Groove

Groove reads native FLAC files and integer PCM WAVE recordings in Blood. Inspect the sample format, see how a stereo recording was stored or find the byte range containing a given sample. The application runs offline and needs no external audio library.

## Build

Install [mise](https://mise.jdx.dev/) and review [mise.toml](mise.toml). Mise builds the pinned [Transfusion](https://github.com/AfkaraLP/transfusion) interpreter once and shares it between projects.

```sh
mise trust
mise install
mise run test
mise run run -- --help
```

**Decode or inspect audio** with the [0.2 decoder](docs/releases/v0.2.0.md). Pass a start and exclusive end in samples per channel to extract an excerpt. Outputs require a fresh path.

```sh
mise run test-decode
mise run run -- inspect build/glass.flac --json
mise run run -- decode build/glass.flac build/music.wav
mise run run -- decode build/glass.flac build/excerpt.wav 1019 5367
```

**Encode integer PCM** with the [0.3 FLAC encoder](docs/releases/v0.3.0.md). Pass repeated tags, a block length or a seek interval in samples. `--direct` disables prediction. The encoder leaves the whole-stream digest unset. Reference flac will warn about that field.

```sh
mise run test-encode
mise run run -- encode build/glass.wav build/take.flac --tag TITLE=Echo --block 1024 --seek 1500
```

**Compare storage choices** with [adaptive stereo and linear prediction](docs/releases/v0.4.0.md). Stereo encoding is automatic. Optional `--lpc N` and `--partitions N` search additional models. Run `mise run test-models` and `mise run run -- stats build/contrasts-auto.flac` to account for every bit of a stereo example.

**Find a sample** with [indexed, streaming decoding](docs/releases/v0.5.0.md). Run `mise run test-seek`, then `mise run run -- locate build/glass.flac 7311`. Rebuild a seek table without changing encoded audio using `mise run run -- reindex build/glass.flac build/new.flac 1024`.

**Cut and join FLAC** with [sample ranges or clock positions](docs/releases/v0.6.0.md). Groove reuses complete subframe payloads and encodes the edges.

```sh
mise run test-edits
mise run run -- cut build/glass.flac build/passage.flac 1020 7311
mise run run -- plan build/glass.flac 0:00.005 0:00.1 build/passage.flac 0 end
mise run run -- assemble build/sequence.flac build/glass.flac 0:00.005 0:00.1 build/passage.flac 0 end
```

**Compare exact samples** across WAVE and FLAC using [positioned PCM reads](docs/releases/v0.7.0.md). Run `mise run test-stream` and `mise run run -- compare build/glass.wav build/glass.flac`. The encoder accepts `--range START END`. The editor can mix FLAC and WAVE inputs with matching formats.

**Find takes and check levels** with [channel meters and interval detection](docs/releases/v0.8.0.md). Try `mise run test-measure`, then `mise run run -- measure build/soundcheck.flac` and `mise run run -- marks build/soundcheck.flac --hold 150 --bridge 3`.

## Commands

With the reference `flac` and `metaflac` utilities on PATH, `mise run oracle` creates a short two-voice recording in `build/` and checks Groove against an independent frame analysis.

```sh
mise run oracle
mise run run -- info build/glass.wav
mise run run -- info build/glass.flac --json
mise run run -- frames build/glass.flac
```

**info** reads [native FLAC metadata](https://www.rfc-editor.org/rfc/rfc9639.html#section-8), including repeated comments, seek points and reserved slots. The directory uses absolute offsets to block headers and payload lengths excluding those four-byte headers. Seek offsets count from the first audio frame. The MD5 is the recorded value. A zero sample total means unknown. RIFF inputs support integer PCM in 8-, 16-, 24- and 32-bit containers with up to eight channels, including [extensible WAVE](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ksmedia/ns-ksmedia-waveformatextensible) files with a smaller valid precision.

**frames** displays a tab-separated packet table. Add `--json` for machine-readable rows. Positions are zero-based samples per channel. A row starting at 6144 with a count of 1024 covers samples 6144 through 7167 inclusive. Offsets and lengths describe whole frames, including their checksums. Assignments 0 through 7 represent independent channels, 8 stores left and difference, 9 stores difference and right, and 10 stores mid and difference.

The scanner tests candidate sync boundaries against frame CRCs, header checksums, sequence numbers and any supplied seek points. It reads a constant audio format throughout the stream. This packet inspection does not decode subframes or verify the recorded PCM digest. Use regular files. The frames, stats and inspect commands hold their inputs in memory and cap them at 256 MiB. Other commands use positioned reads. Output paths must be new. Leave room for a staged copy beside the destination. Ogg FLAC, floating-point WAVE, RF64 and trailing tags are outside this reader.
