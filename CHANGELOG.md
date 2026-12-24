# Changelog

## 0.29.0

Groove now builds with [Blood](https://blood-lang.org) itself.

**New**

- [A page](https://onenoted.github.io/blood-groove/) that opens your FLAC and WAV files in the browser, draws their spectrogram, checks every frame and saves passages. Nothing is uploaded.
- The [studio](https://onenoted.github.io/blood-groove/studio/) and the [practice page](https://onenoted.github.io/blood-groove/practice/) can be opened without installing anything.
- Programs for Linux (x86-64 and arm64) and macOS (Apple silicon) with every release.
- Files carry the MD5 digest of their audio. `verify` and a full `decode` check it.
- The encoder fits its predictors better. The demo song went from 863 to 756 KB.
- `--help` for every command, and guides by topic.
- FLAC files between ID3 tags, and files with the block sizes of old versions of Flake.

**Changed**

- Commands that had a second one to show the plan are now one: without `-o` they only show it. This goes for `duet`, `join` (which was `plan` and `assemble`), `montage`, `tags`, `art`, `cues`, `album`, `split`, `align` (which was also `stereo`), `normalize`, `salvage` and `reconcile`.
- Parts are given with `--range START END` in `decode` and `solo`, and `reindex` takes `--seek`.
- `inspect` is `frames --models`, `exercise` is `duet`, `montage-slice` is `montage --slice`, `measure --bins` is `measure --columns`.
- `tags` applies its options in a fixed order: clear, drop, set, add.
- A message about a damaged file says which file it is.
- Several fields have other names in JSON: those of `info`, `stats`, `verify`, `frames`, `locate`, `compare`, `join`, `montage`, `align`, `art`, `split`, `album` and `normalize`. What is not there is `null` or left out, not 0 or an empty text. The reports of `measure`, `marks`, `loudness`, `headroom`, `pitch`, `spectrum`, `duet`, `coach`, `tags`, `salvage` and `reconcile` kept theirs.

**Gone**

- `help COMMAND`. Use `COMMAND --help`.

## Earlier versions

- 0.28.0: Find the delay between two recordings and pair them, extract one channel
- 0.27.0: Plucked strings, and a practice page that follows the score
- 0.26.0: The montage studio with a mixer in WebAssembly
- 0.25.0: Edit lists with fades, crossfades and reversed clips
- 0.24.0: A page to review loudness and try a gain
- 0.23.0: One good file from two damaged copies
- 0.22.0: Recover the intact frames of a damaged file
- 0.21.0: Peaks between samples, and a gain to a target loudness
- 0.20.0: Loudness after EBU R 128
- 0.19.0: Albums from a manifest, with named tracks
- 0.18.0: Check a whole recording, list parts of it
- 0.17.0: Split an album into tracks, listen to its transitions
- 0.16.0: Read and write cue sheets
- 0.15.0: Pictures in FLAC files
- 0.14.0: Change tags without touching the audio
- 0.13.0: Practice scores and a report on tuning
- 0.12.0: Spectrograms you can play
- 0.11.0: Pitch of a single voice
- 0.10.0: Spectrum of a passage
- 0.9.0: The demo song and the listening page
- 0.8.0: Peaks, levels, silence and takes
- 0.7.0: WAV and FLAC in one edit, comparison of samples
- 0.6.0: Cuts and joins to the sample
- 0.5.0: Seeking, and new seek tables
- 0.4.0: Stereo coding, linear prediction and a report on storage
- 0.3.0: A FLAC encoder
- 0.2.0: A FLAC decoder
- 0.1.0: Lists the frames of a FLAC file
