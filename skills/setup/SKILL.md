---
name: setup
description: Use when the user sets up the audio tools of a game project, asks what is missing to make sounds or music, or when an audio script fails on a missing tool or SoundFont. Checks and explains; installs only plinkfx, in the plugin's data folder.
---

# Setup

1. Run the check on the game project. Keep the `CLAUDE_PLUGIN_DATA` assignment: it tells the
   script where plinkfx is installed.

   ```sh
   CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/setup_check.py" "<project folder>"
   ```

   On Windows, in PowerShell:

   ```powershell
   $env:CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}"; python "${CLAUDE_PLUGIN_ROOT}/scripts/setup_check.py" "<project folder>"
   ```

   It prints one `ok` or `missing` line per item. It exits 0 when everything is there, 1 when
   something is missing.

2. If `plinkfx` is `missing`, run its printed install line (the Windows one is PowerShell),
   then run the check again. It copies the plugin's `package.json` and `package-lock.json` into
   the plugin's data folder and runs `npm ci` there. `plinkfx` is also `missing` when the
   plugin's lock file differs from the copied one, after a plugin update: the same line redoes
   the install. It needs Node.js: if `npm` is not found, ask the user to install it.

3. Explain the result to the user, in their language. For each missing item, say what it is
   for and give the install line of their system, as printed:

   | Item | Used for |
   |---|---|
   | `fluidsynth` | renders MIDI through a SoundFont (music) |
   | `ffmpeg` | mixes, encodes and measures audio |
   | `plinkfx` | synthesises sound effects |
   | `mido` | writes the MIDI files (music) |
   | `soundfont` | the instruments of the music; it needs a licence entry in the project |

4. A SoundFont that is installed but has no licence entry is listed with the command that
   records it. Ask the user where it comes from and under which licence: never guess. For
   the Debian package `fluid-soundfont-gm`, `FluidR3_GM.sf2` is MIT, by Frank Wen. Run the
   command only when the user agrees.

Apart from `plinkfx` (step 2), never install a tool or download a SoundFont: the user does it,
then asks to check again.
