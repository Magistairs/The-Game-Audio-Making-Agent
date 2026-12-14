# music-adaptive

## Run mode

`unattended`, once FluidSynth, ffmpeg, mido and a SoundFont with a licence entry are installed
and recorded. Listening to the result stays human.

## Cost and API keys

Free: local tools only, no API key.

## Output licence

Depends on the SoundFont. The manifest entry of each file (full loop, layer, variant) copies
the licence and attribution of the SoundFont's entry, and names the SoundFont. Check that
licence before shipping: some SoundFonts restrict the use of the music rendered with them. The
melody is written for the project; it must not copy an existing one.

## Styles covered

Instrumental loops in the styles of `music-soundfont`, from one score: the full loop, aligned
layers that sum back to it, and variants with another tempo or transposed (drums untouched).
No re-orchestrated variants, stingers or transitions, and no runtime playback or fading.

## Output check

The full loop and each variant: `scripts/measure.py --category music --loop` (true peak,
clipped runs, DC offset, loudness, leading, trailing and inner silence, loop seam). Each layer:
true peak, clipped runs, DC offset, loop seam and total silence only. If any file fails, nothing
is written or recorded. The check does not judge how the music sounds.
