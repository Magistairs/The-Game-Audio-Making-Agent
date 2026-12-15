---
name: sfx-plinkfx
description: Use when the user wants a synthesised sound effect (UI click, coin, jump, hit, explosion...) added to a game project. Renders a plinkfx catalogue sound, or a recipe of the project, to WAV and OGG, measures it and records its CC0 licence. No API key.
---

# Sound effects through plinkfx

Facts to choose this process: [sheet.md](sheet.md). It needs ffmpeg and the pinned plinkfx;
if the script reports one missing, give the user the install line it prints and stop.

**File names in commands.** If a file or folder name in a recipe or output path has a control
character, newline included, or one of ``$ ` " \ ; & | < > ( )``, never put it in a shell
command: stop and ask the user to rename the file. The script's own name check comes too late:
the shell expands the command first.

1. Pick a sound by name. List the catalogue (name, plinkfx category, description), or one
   category of it (`python` instead of `python3` on Windows). The script runs the plugin's
   pinned plinkfx: never use `npx` or another copy.

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sfx_plinkfx.py" --list [category]
   ```

2. Render it into the game project (`python` instead of `python3` on Windows):

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sfx_plinkfx.py" "<project folder>" "<name>" --category ui|impact
   ```

   `--category` picks the loudness target: `ui` for interface sounds and quiet feedback,
   `impact` for louder gameplay events. It writes `assets/audio/<name>.wav` and `.ogg` and
   their entries in `audio-licences.json`. A loop sound also gets its seam checked.
   When the game is a web game that loads OGG, pass `--format ogg` so that only the OGG is written.

   For a sound the game plays many times in a row (footsteps, hits, shots, UI ticks), add
   `--variants N` (2 to 4): it writes `<name>-1` to `<name>-N` instead, and the game picks one
   at random each time. If one variant fails, none is written.

   Before measuring, the script corrects the render: a gain towards the loudness target
   (maximum momentary loudness, integrated for a loop), held 0.5 dB under the true peak
   limit, then (except for loops) a cut of leading or trailing silence beyond the limit,
   with a short fade. It prints the gain and the cut: tell the user.

3. Exit code 1 means a measurement still failed after the correction (`FAIL` lines, for
   example a loudness target the peak limit does not let the sound reach): nothing was written
   to the project. Tell the user which check failed, and offer another sound (or, for a recipe
   of the project, a change to it). Never change the targets or process the audio further to
   make it pass. Exit code 2 means the sound could not be made: report the message. The script
   refuses this way to overwrite a sound that `audio-licences.json` records from another
   source: add `--replace` only if the user wants to replace that sound.

4. Ask the user to listen to the OGG file, as a Markdown link to its absolute path
   (`[name.ogg](file:///abs/path/name.ogg)`): a bare URL is often not clickable in a terminal,
   and some desktops do not open WAV files. In an interactive session, offer to play it
   (`ffplay -nodisp -autoexit "<file>"`). To compare several short sounds, also give one OGG
   that plays each three times with short gaps, in an order you state: one hit is too short
   to judge. You cannot hear them: never say a sound is good.

5. When no catalogue sound fits, make a recipe of the project. Start from the closest catalogue
   sound, `<sound>`: print it (`plinkfx show <sound>`, the plugin's pinned copy, on Linux and
   Windows):

   ```sh
   node "${CLAUDE_PLUGIN_ROOT}/node_modules/plinkfx/dist/cli.js" show <sound>
   ```

   Save the JSON as `audio/sfx/<recipe>.json` in the game project, change it, and render it
   with the command of step 2, giving the recipe path relative to the project instead of a
   sound name. `<recipe>` is a new name of letters, digits, `-` and `_`, which names the output
   files: it must differ from the sounds already in `assets/audio/`, unless the user wants to
   replace one.

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sfx_plinkfx.py" "<project folder>" "audio/sfx/<recipe>.json" --category ui|impact
   ```

   Ask the user to listen (step 4), change the recipe from what they say, and render again
   after each round. The recipe is the source of the sound: keep it committed.
