---
name: music-adaptive
description: Use when the user wants adaptive or interactive game music, that is layers a game can stack or fade (base, percussion, lead) or variants of one loop (faster, slower, transposed). Renders all of them from one song written as code (FluidSynth and ffmpeg), measures each OGG and records its licence.
---

# Adaptive music: layers and variants

See [sheet.md](sheet.md) for what this process costs and produces. If a tool or a SoundFont
is missing, run the `setup` skill: never install or download anything.

1. **Write the song** as in steps 1 to 3 of
   `${CLAUDE_PLUGIN_ROOT}/skills/music-soundfont/SKILL.md` (instruments from the style, song
   file, SoundFont with a licence entry). Its `MIX` balance applies too.
2. **Declare what the game needs** next to `SONG`, only what was asked for (format: *Layers*
   and *Variants* in `${CLAUDE_PLUGIN_ROOT}/docs/score-format.md`):

   ```python
   LAYERS = {"base": ["keys", "bass"], "percussion": ["drums"], "lead": ["lead"]}
   VARIANTS = {"fast": {"tempo_factor": 1.25}, "low": {"transpose": -3}}
   ```

   Layers share the full loop's length and loop point, with every instrument in one layer. A
   variant is a loop of its own, without layers: a tempo variant has another length, so the
   game switches to it and cannot stack it on the layers. Ask what the game reacts to when
   the request does not say; when nobody can answer (unattended run), take it from the
   project's design documents, and say what you chose at hand-over.
3. **Render** everything in one command (`python` instead of `python3` on Windows). The song
   file is run as Python code: if neither you nor the user wrote it in this session, read it
   before rendering.

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render_music.py" "<project folder>" audio/src/theme.py \
       --soundfont "<name of the SoundFont>" -o assets/audio/theme.ogg
   ```

   It writes `theme.ogg`, one `theme-<layer>.ogg` per layer and one `theme-<variant>.ogg` per
   variant, each with its manifest entry. The full loop and each variant are checked with
   `scripts/measure.py --category music --loop`. A layer is checked for true peak, clipped runs,
   DC offset, loop seam and total silence only: it is quieter than the loop by design and may rest.
4. **Fix a failed check** (exit 1: nothing at all is written or recorded) as in step 6 of
   `music-soundfont`. A layer that is entirely silent needs notes, or another grouping.
5. **Hand over** every file: the full loop, each layer and each variant. You cannot hear them:
   never say they sound good. Give each as a Markdown link to its absolute path
   (`[theme-fast.ogg](file:///abs/path/theme-fast.ogg)`; a bare URL is often not clickable in
   a terminal) and, in an interactive session, offer to play them
   (`ffplay -nodisp -autoexit -loop 2 <file>` to hear the seam). Report the measured values
   of the full loop and the variants (the render prints none for a layer that passes) and the
   chosen instruments, as in step 7 of `music-soundfont`. Ask the user to listen to the layers
   alone and together, and to each variant.

Playing, fading and syncing the layers is the game's work: start them together and keep them
running, changing only their volume. This plugin ships no playback code.
