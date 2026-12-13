---
name: sfx-plinkfx
description: Use when the user wants a synthesised sound effect (UI click, coin, jump, hit, explosion...) added to a game project. Renders a plinkfx sound to WAV and OGG, measures it and records its CC0 licence. No API key.
---

# Sound effects through plinkfx

Facts to choose this process: [sheet.md](sheet.md). It needs ffmpeg and the pinned plinkfx;
if the script reports one missing, give the user the install line it prints and stop.

1. Pick a sound by name. List the catalogue (name, plinkfx category, description), or one
   category of it (`python` instead of `python3` on Windows). The script runs the plugin's
   pinned plinkfx: never use `npx` or another copy.

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sfx_plinkfx.py" --list [category]
   ```

   If it says plinkfx is not available, give the user the install line it prints and stop.

2. Render it into the game project (`python` instead of `python3` on Windows):

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sfx_plinkfx.py" "<project folder>" <name> --category ui|impact
   ```

   `--category` picks the loudness target: `ui` for interface sounds and quiet feedback,
   `impact` for louder gameplay events. It writes `assets/audio/<name>.wav` and `.ogg` and
   their entries in `audio-licences.json`. A loop sound also gets its seam checked.

   Before measuring, the script corrects the render: a gain towards the loudness target
   (maximum momentary loudness, integrated for a loop), held 0.5 dB under the true peak
   limit, then (except for loops) a cut of leading or trailing silence beyond the limit,
   with a short fade. It prints the gain and the cut: tell the user.

3. Exit code 1 means a measurement still failed after the correction (`FAIL` lines, for
   example a loudness target the peak limit does not let the sound reach): nothing was written
   to the project. Tell the user which check failed, and offer another sound. Never edit the
   plinkfx recipe, change the targets or process the audio further to make it pass. Exit code
   2 means the sound could not be made: report the message.

4. Ask the user to listen to the OGG file, as a Markdown link to its absolute path
   (`[name.ogg](file:///abs/path/name.ogg)`): a bare URL is often not clickable in a terminal,
   and some desktops do not open WAV files. In an interactive session, offer to play it
   (`ffplay -nodisp -autoexit <file>`). You
   cannot hear them: never say a sound is good.
