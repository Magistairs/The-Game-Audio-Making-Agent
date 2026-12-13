---
name: sfx-plinkfx
description: Use when the user wants a synthesised sound effect (UI click, coin, jump, hit, explosion...) added to a game project. Renders a plinkfx sound to WAV and OGG, measures it and records its CC0 licence. No API key.
---

# Sound effects through plinkfx

Facts to choose this process: [sheet.md](sheet.md). It needs ffmpeg and the pinned plinkfx;
if the script reports one missing, give the user the install line it prints and stop.

1. Pick a sound by name. List the catalogue (name, plinkfx category, description), or one
   category of it. Use this pinned copy, never `npx`, and run it from the plugin folder (on
   Windows its shim would run a `node.exe` found in the current folder):

   ```sh
   (cd "${CLAUDE_PLUGIN_ROOT}" && node_modules/.bin/plinkfx list [category])
   ```

   If that file does not exist, plinkfx is not installed: give the user this line and stop.

   ```sh
   npm ci --prefix "${CLAUDE_PLUGIN_ROOT}"
   ```

2. Render it into the game project (`python` instead of `python3` on Windows):

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sfx_plinkfx.py" "<project folder>" <name> --category ui|impact
   ```

   `--category` picks the loudness target: `ui` for interface sounds and quiet feedback,
   `impact` for louder gameplay events. It writes `assets/audio/<name>.wav` and `.ogg` and
   their entries in `audio-licences.json`. A loop sound also gets its seam checked.

   Before measuring, the script corrects the render: a gain towards the loudness target,
   held 0.5 dB under the true peak limit, then (except for loops) a cut of leading or
   trailing silence beyond the limit, with a short fade. It prints the gain and the cut:
   tell the user.

3. Exit code 1 means a measurement still failed after the correction (`FAIL` lines, for
   example a loudness target the peak limit does not let the sound reach): nothing was written
   to the project. Tell the user which check failed, and offer another sound. Never edit the
   plinkfx recipe, change the targets or process the audio further to make it pass. Exit code
   2 means the sound could not be made: report the message.

4. Ask the user to listen to the files, as clickable `file://` links of their absolute paths;
   in an interactive session, offer to play them (`ffplay -nodisp -autoexit <file>`). You
   cannot hear them: never say a sound is good.
