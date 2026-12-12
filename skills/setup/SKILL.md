---
name: setup
description: Use when the user sets up the audio tools of a game project, asks what is missing to make sounds or music, or when an audio script fails on a missing tool or SoundFont. Checks and explains, installs nothing.
---

# Setup

1. Run the check on the game project (`python` instead of `python3` on Windows):

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/setup_check.py" "<project folder>"
   ```

   It prints one `ok` or `missing` line per item. It exits 0 when everything is there, 1 when
   something is missing.

2. Explain the result to the user, in their language. For each missing item, say what it is
   for and give the install line of their system, as printed:

   | Item | Used for |
   |---|---|
   | `fluidsynth` | renders MIDI through a SoundFont (music) |
   | `ffmpeg` | mixes, encodes and measures audio |
   | `plinkfx` | synthesises sound effects |
   | `mido` | writes the MIDI files (music) |
   | `soundfont` | the instruments of the music; it needs a licence entry in the project |

3. A SoundFont that is installed but has no licence entry is listed with the command that
   records it, and no install line. Ask the user where it comes from, under which licence
   and which attribution (credit) it asks for: never guess. For the Debian package
   `fluid-soundfont-gm`, `FluidR3_GM.sf2` is MIT and its attribution is Frank Wen. Run the
   command only when the user agrees.

Never install a tool or download a SoundFont: the user does it, then asks to check again.
