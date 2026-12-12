---
name: music-soundfont
description: Use when the user wants music or a music loop for a game, made from a song written as code and rendered through a SoundFont (FluidSynth and ffmpeg). Produces a measured OGG loop and records its licence.
---

# Music through a SoundFont

See [sheet.md](sheet.md) for what this process costs and produces. If a tool or a SoundFont
is missing, run the `setup` skill: never install or download anything.

1. **Write the song** in the game project (for example `audio/src/theme.py`), in the format of
   `${CLAUDE_PLUGIN_ROOT}/docs/score-format.md`. A full example is
   `${CLAUDE_PLUGIN_ROOT}/examples/night_walk.py`. Compose your own melody: a style reference
   given by the user describes a track, never copy its melody. End the song so that it leads
   back to its start, since it loops.
2. **Choose a SoundFont** that fits the game, among those listed with `"kind": "soundfont"` in
   the project's `audio-licences.json`. Without an entry the render stops: run the `setup`
   skill, which records one with the user's agreement. Never guess a licence.
   If the SoundFont's file name (or a sub-folder name) has a control character, newline
   included, or one of ``$ ` " \ ; & | < > ( )``, never put it in a shell command: stop and
   ask the user to rename it.
   The manifest names an installed SoundFont by its file name only, and the render needs its
   full path: look for that name under `/usr/share/sounds/sf2`, `/usr/share/sounds/sf3`,
   `/usr/share/soundfonts` or `~/soundfonts` (on Windows, `%USERPROFILE%\soundfonts`).
3. **Render** (`python` instead of `python3` on Windows):

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render_music.py" "<project folder>" audio/src/theme.py \
       --soundfont "<full path of the SoundFont>" -o assets/audio/theme.ogg
   ```

   Relative paths start at the project folder. Each instrument is rendered to its own stem,
   the stems are mixed, the mix is set to the music loudness target and encoded, then checked
   with `scripts/measure.py --category music --loop`.

4. **Balance** with a `MIX` dictionary in the song file, the gain of an instrument in dB (0
   when absent): `MIX = {"drums": -3, "lead": 2}`.
5. **Fix a failed check** (exit 1: nothing is written or recorded):
   - `true peak`: lower the gain of the loudest instrument, often the drums;
   - `leading silence` or `trailing silence`: start and end the song with notes, not rests;
   - `loop seam`: make the last bar lead into the first.
6. **Hand over** the file for the user to listen to. You cannot hear it: never say it sounds
   good. Report the measured values and what they should listen for, such as the loop point
   and the balance of the instruments.
