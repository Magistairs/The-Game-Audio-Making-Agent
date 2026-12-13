# music-soundfont

## Run mode

Unattended, once FluidSynth, ffmpeg, mido and a SoundFont with a licence entry are installed
and recorded. Listening to the result stays human.

## Cost and API keys

Free: local tools only, no API key.

## Output licence

Depends on the SoundFont. The manifest entry of the loop copies the licence and attribution of
the SoundFont's entry, and names the SoundFont. Check that licence before shipping: some
SoundFonts restrict the use of the music rendered with them. The melody is written for the
project; it must not copy an existing one.

## Styles covered

Loops of instrumental music that General MIDI instruments and a drum kit can play: chiptune
and electronic (with a fitting SoundFont), orchestral, folk, pop, rock, jazz, ambient. The
quality is that of the SoundFont.
No voice, no effects beyond the SoundFont and FluidSynth's defaults. A song may declare layers,
written as one loop each next to the full loop; playing or fading them is the game's work.

## Output check

`scripts/measure.py --category music --loop`: true peak, loudness, leading and trailing
silence, loop seam. Each layer is checked for true peak, loop seam and total silence only. If
the loop or a layer fails, nothing is written. The check does not judge how the music sounds.
