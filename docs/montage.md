# Rearrange Citrus FM

The composition lasts sixteen seconds. [Turning Glass](../examples/turning.json) keeps twelve, including a reversed answer to the opening phrase and an echo halfway through. The JSON file stores decisions. You need the original audio to change the mix.

From the repository root, [install the toolchain](../README.md) and render the demo if you have not already done so.

```sh
mkdir -p build
mise run run -- demo build/citrus.wav
mise run editor -- build/citrus.wav build/studio.html --edit examples/turning.json --title "Citrus FM"
```

Open the HTML file directly in a modern browser with WebAssembly enabled. All editing takes place in memory. Treat the HTML as a copy of the selected audio when sharing it.

## Try three edits

1. Play the mix. In the lower waveform, amber marks the selected clip. Shaded bands indicate dissolves. Click the second clip button and listen again. Toggle Reverse and notice how the source counter changes direction. Choose Undo to restore the earlier version.
2. Enter 120000 in **At**. Split the third clip here. The incoming fade has finished, so the two new parts can play independently without a change at the seam. Reduce Gain on the second half to 700, then audition the mix. To remove an interior passage, split at each edge, select the middle clip and choose Remove.
3. On the top deck, set In to 192000 and Out to 216000. Press Space to audition the selection. Quiet edges can move each boundary by up to three milliseconds to a sample with lower combined energy in the listening channels. Listen again. Add this material with Append or replace the active clip. Use a short overlap to soften the join.

The top transport plays the original selection, even when the selected clip plays backwards in the mix. Its waveform, spectral map, rehearsal results and review meters all refer to the source. Use Play mix for the arrangement. Use Left and Right on the mix waveform to move 100 milliseconds or hold Shift to step by a sample. At the end of playback, seek to the desired position to resume.

## Save and resume

**Save list** downloads a JSON file. Keep it with the original recording. **Open list** replaces the current decisions after validation. If the study has a different time range, export a fresh page with the saved list. Use `--edit` immediately after the HTML path. The file selects the required region, so omit `--range`.

```sh
mise run editor -- build/citrus.wav build/revision.html --edit montage.json --title "Citrus FM"
mise run run -- montage-plan build/citrus.wav montage.json
mise run run -- montage build/citrus.wav montage.json build/master.flac
mise run run -- verify build/master.flac
mise run run -- study build/master.flac build/review.html --review
mise run run -- montage-show build/master.flac > build/restored.json
```

Preview WAV uses the monitored 16-bit listening channels. The native renderer uses every channel at the original bit depth. Higher-resolution inputs can produce different rounding in a preview. Neither download includes your original recording. Closing the page clears its current edits and up to 64 undo steps.

## Understand a list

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

Source positions are absolute and zero-based, with exclusive ends. Rate and total duration must match. A list has no recording path or fingerprint, so use care when two sources match those properties. The title must be a nonempty single line up to 240 UTF-8 bytes.

Each clip plays once. The second clip above starts at output sample 46800 and plays original samples 47999 down to 24000. Its first 1200 samples crossfade with the end of the opening clip. The result lasts 70800 samples. The gain scale runs from 0 to 1000, defaulting to unity. Fades apply in playback order. Overlaps always belong to the incoming clip and cannot extend into an earlier overlap. See [mixing rules](releases/v0.25.0.md) for precise endpoints.

A [slice](releases/v0.26.0.md) uses output positions and returns another list. Both trim and split reject boundaries inside a fade or overlap to keep surviving samples unchanged. Use a straight cut on a rendered master to extract such a region.

## Rounding

For integer rendering, Groove multiplies the signed sample by its thousandths gain and exact linear fade ratio. Overlapping values combine with complementary weights before rounding once to the nearest integer. Exact half samples round away from zero. For example, 750 at a gain of 18 produces 14. The same calculation runs in the browser at preview depth.

The intermediate products fit in 64 bits because each clip spans at most four million samples, and the largest signed magnitude is 2³¹. The mixer separates whole units and remainders before applying the overlap weights. This avoids multiplying two long fade lengths by a sample at full scale. Older floating-point renders can differ by one count at ties.

## Limits

The editor previews four million interleaved source samples across one or two channels. For longer sources choose a shorter range before you begin. Native montage accepts sixteen million interleaved samples across all source channels. Both allow up to 256 clips and four million output samples per channel. For whole albums, consider [assembly](releases/v0.6.0.md) or an [album manifest](albums.md).
