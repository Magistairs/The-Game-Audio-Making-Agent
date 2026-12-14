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
   something is missing. On Python older than 3.12 it prints only `python: too old (X.Y, needs 3.12)`
   and exits 1.

2. Explain the result to the user, in their language. For each missing item, say what it is
   for and give the install line of their system, as printed:

   | Item | Used for |
   |---|---|
   | `fluidsynth` | renders MIDI through a SoundFont (music) |
   | `ffmpeg` | mixes, encodes and measures audio |
   | `node` | runs plinkfx (sound effects) |
   | `plinkfx` | synthesises sound effects |
   | `mido` | writes the MIDI files (music) |
   | `soundfont` | the instruments of the music; it needs a licence entry in the project |

3. A SoundFont that is installed but has no licence entry is listed with the command that
   records it, and no install line. Ask the user where it comes from, under which licence
   and which attribution (credit) it asks for: never guess. Two are known:

   | SoundFont | Licence | Attribution |
   |---|---|---|
   | `MuseScore_General` (recommended) | MIT, parts PD or CC0 | S. Christian Collins, FluidR3 by Frank Wen |
   | `FluidR3_GM.sf2` (fallback, Debian package `fluid-soundfont-gm`) | MIT | Frank Wen |

   Run the command only when the user agrees.

   These three values often come from a readme or a download page. Never build the command when
   the source, licence or attribution has a control character, newline included, or one of
   ``$ ` " \ ; & | < > ( )``: the shell could run it. Ask the user for the value without those
   characters instead.

   A SoundFont whose file name (or a sub-folder name) has a control character, newline
   included, or one of ``$ ` " \ ; & | < > ( )`` is listed as skipped. Never put such a name
   in a shell command, even if you found it another way: stop and ask the user to rename it.

Never install a tool or download a SoundFont: the user does it, then asks to check again.
