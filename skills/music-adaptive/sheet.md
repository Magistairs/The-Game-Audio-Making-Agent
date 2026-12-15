# music-adaptive

## Run mode

`unattended`, once FluidSynth, ffmpeg, mido and a SoundFont are installed. Listening to the result stays human.

## Cost and API keys

Free: local tools only, no API key.

## Output licence

Depends on the SoundFont. The manifest entry of each file (full loop, layer, variant, track of a set) copies
the licence and attribution of the SoundFont's entry (empty when it has none: the licence is
yours to fill in), and names the SoundFont. Check that licence before shipping: some SoundFonts restrict the use of the music rendered with them. The
melody is written for the project; it must not copy an existing one.

## Styles covered

Instrumental loops in the styles of `music-soundfont`. From one score: the full loop, aligned
layers that sum back to it, and variants with another tempo or transposed (drums untouched).
From one score per track: a track set, different loops with the same tempo and metre that a
game switches between on a bar line. No re-orchestrated variants, stingers or transitions, and
no runtime playback or fading. Menu music needs no switch points: use `music-soundfont`.

## Track sets

Use one when the game leaves a piece of music for a different one (stages of a run, a boss),
not to make the same music fuller (layers) or faster (variants). The JSON manifest written
beside the loops holds `sample_rate` and, per track of `tracks`:

| Field | Value |
|---|---|
| `file` | the OGG loop, next to the manifest |
| `loop_samples` | its length in samples |
| `tempo` | beats per minute |
| `switch_points` | samples from the start of the loop, on bar lines |

The game switches at the next switch point of the playing track, with a short cross-fade it
owns. Example: a boss arrives 3 s into `stage`, whose `switch_points` are `[0, 192000, ...]`
at 48000 Hz (one every 4 s): the game starts `boss` at 4 s and fades `stage` out. Code and
details: [SKILL.md](SKILL.md#how-a-game-switches-tracks).

## Output check

The full loop, each variant and each track of a set:
`scripts/measure.py --category music --loop` (true peak, clipped runs, DC offset, loudness,
leading, trailing and inner silence, loop seam). Each layer: true peak, clipped runs, DC offset,
loop seam and total silence only. If any file fails, nothing is written or recorded. The check
does not judge how the music sounds.
