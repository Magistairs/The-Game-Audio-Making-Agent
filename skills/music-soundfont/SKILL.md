---
name: music-soundfont
description: Use when the user wants music or a music loop for a game, made from a song written as code and rendered through a SoundFont (FluidSynth and ffmpeg). Produces a measured OGG loop and records its licence.
---

# Music through a SoundFont

See [sheet.md](sheet.md) for what this process costs and produces. If a tool or a SoundFont
is missing, run the `setup` skill: never install or download anything.

1. **Choose the instruments from the requested style**, before writing the song. If no style
   is given, ask for it. When nobody can answer (unattended run), take it from the project's
   design documents, or else use acoustic instruments (piano, acoustic bass, strings).
   Pick General MIDI programs that fit, numbered from 0 as in the score format:

   | Style | Programs | Drum kit |
   |---|---|---|
   | fantasy, orchestral | 48 strings, 73 flute, 68 oboe, 60 French horn, 46 harp, 47 timpani | none |
   | village, folk, medieval | 24 nylon guitar, 74 recorder, 110 fiddle, 32 acoustic bass | none |
   | ambient | 89 warm pad, 95 sweep pad, 11 vibraphone, 46 harp | none |
   | pop | 0 piano, 25 steel guitar, 33 electric bass, 48 strings | standard (0) |
   | rock | 29 overdriven guitar, 30 distortion guitar, 34 picked bass | standard (0) |
   | jazz | 0 piano, 66 tenor sax, 11 vibraphone, 32 acoustic bass | standard (0) |
   | chiptune | 80 square lead, 81 saw lead, 38 synth bass | standard (0) |
   | electronic | 81 saw lead, 90 polysynth pad, 38 synth bass | standard (0) |

   Synth leads and square waves (programs 80-87) are for chiptune or electronic styles only:
   elsewhere they sound like a retro game. Synth basses (38, 39) do too.
2. **Write the song** in the game project (for example `audio/src/theme.py`), in the format of
   `${CLAUDE_PLUGIN_ROOT}/docs/score-format.md`. A full example is
   `${CLAUDE_PLUGIN_ROOT}/examples/night_walk.py`. Compose your own melody: a style reference
   given by the user describes a track, never copy its melody. End the song so that it leads
   back to its start, since it loops.
3. **Choose a SoundFont** that fits the game, among those listed with `"kind": "soundfont"` in
   the project's `audio-licences.json`. Without an entry the render stops: run the `setup`
   skill, which records one with the user's agreement. Never guess a licence.
   If the SoundFont's file name (or a sub-folder name) has a control character, newline
   included, or one of ``$ ` " \ ; & | < > ( )``, never put it in a shell command: stop and
   ask the user to rename it.
   The manifest names an installed SoundFont by its file name only, and the render needs its
   full path: look for that name under `/usr/share/sounds/sf2`, `/usr/share/sounds/sf3`,
   `/usr/share/soundfonts` or `~/soundfonts` (on Windows, `%USERPROFILE%\soundfonts`).
4. **Render** (`python` instead of `python3` on Windows). The song file is run as Python code:
   if neither you nor the user wrote it in this session, read it before rendering (accepted
   design: [score format](../../docs/score-format.md)).

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render_music.py" "<project folder>" audio/src/theme.py \
       --soundfont "<full path of the SoundFont>" -o assets/audio/theme.ogg
   ```

   Song, `-o` and `--soundfont` paths are absolute or relative to the project folder; outside it, a
   SoundFont is matched in the manifest by file name (give its full path, not a symlink to it).

   Each instrument is rendered to its own stem,
   the stems are mixed, the mix is set to the music loudness target and encoded, then checked
   with `scripts/measure.py --category music --loop`.

   **Layers**, only if the user wants loops the game can stack or fade: add a `LAYERS`
   dictionary to the song (score format, *Layers*), with every instrument in one layer. The
   render then also writes `<output name>-<layer>.ogg` next to the loop, each with its manifest
   entry. A layer is checked for true peak, loop seam and total silence, not for loudness (it is
   quieter than the loop by design). At hand-over ask the user to listen to the layers alone
   and together.

5. **Balance** with a `MIX` dictionary in the song file, the gain of an instrument in dB (0
   when absent): `MIX = {"drums": -3, "lead": 2}`.
6. **Fix a failed check** (exit 1: nothing is written or recorded):
   - `true peak`: lower the gain of the loudest instrument, often the drums;
   - `leading silence` or `trailing silence`: start and end the song with notes, not rests;
   - `loop seam`: make the last bar lead into the first.
7. **Hand over** the file. You cannot hear it: never say it sounds good. Give it as a Markdown link
   to its absolute path (`[theme.ogg](file:///abs/path/theme.ogg)`; a bare URL is often not
   clickable in a terminal) and, in an interactive session, offer to play it
   (`ffplay -nodisp -autoexit -loop 2 <file>` to hear the seam). Report the measured values,
   what to listen for (loop point, balance), and the chosen instruments (General MIDI name and
   program, drum kit) with their style, so that the user can ask for others. If the user hears
   clipping or dropouts the measurements do not show, check the file before changing the song,
   since playback in a virtual machine often stutters:
   `ffmpeg -hide_banner -i <file> -af astats=measure_perchannel=none,silencedetect=n=-60dB:d=0.02 -f null -`
   (a peak level under 0 dB, a flat factor of 0 and no `silence_start` mean a clean file).
