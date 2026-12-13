# The Game Making Agent: Audio

A [Claude Code](https://claude.com/claude-code) plugin that makes the audio of a game: sound
effects and music loops, written into your project as ready-to-use OGG files, measured, and
with their licence recorded.

Listen to three loops that Claude wrote as code and rendered through the MuseScore_General
SoundFont ([licences](examples/audio-licences.json)):

- [fantasy.ogg](https://github.com/Magistairs/The-Game-Making-Agent-Audio/raw/main/examples/fantasy.ogg):
  a gentle fantasy loop for flute, harp, strings and horn ([source](examples/fantasy.py)).
- [action_rock.ogg](https://github.com/Magistairs/The-Game-Making-Agent-Audio/raw/main/examples/action_rock.ogg):
  a driving rock loop for an action game, with distorted guitars, bass, drums and a lead
  ([source](examples/action_rock.py)).
- [fantasy_battle.ogg](https://github.com/Magistairs/The-Game-Making-Agent-Audio/raw/main/examples/fantasy_battle.ogg):
  an orchestral battle loop for a fantasy RPG fight, with galloping strings, timpani, horns,
  trumpet and choir ([source](examples/fantasy_battle.py)).

And a sound effect from a plinkfx recipe of its own, CC0:
[sword-clash.ogg](https://github.com/Magistairs/The-Game-Making-Agent-Audio/raw/main/examples/sword-clash.ogg),
two blades ringing and scraping ([recipe](examples/sfx/sword-clash.json)).

> **Status: early (0.1).** Two processes work: synthesised sound effects and SoundFont music.
> Linux and Windows. Expect changes.

## What it does

You ask Claude for a sound ("a coin pickup", "a calm village loop") and a **process** makes
it. A process is a Claude Code skill plus scripts:

| Process | Makes | Needs | Output licence |
|---|---|---|---|
| `sfx-plinkfx` | sound effects synthesised by [plinkfx](https://github.com/maximilianfeix/plinkfx): interface, pickups, jumps, hits, explosions, magic... | ffmpeg, Node.js | CC0, no credit needed |
| `music-soundfont` | instrumental music loops: Claude writes the song as Python, which is rendered to MIDI, then to one stem per instrument through a SoundFont, then mixed | FluidSynth, ffmpeg, mido, a SoundFont | that of the SoundFont |

A third skill, `setup`, checks what is missing and tells you how to install it.

Every process:

- **runs locally and for free**: no API key, no account, no network once installed;
- **measures its output** (true peak, loudness, leading and trailing silence, loop seam) and
  refuses to write a file that fails. Sound effects are corrected first (gain, silence trim);
- **records the licence** of every file it writes, and of every SoundFont it used, in
  `audio-licences.json` at the root of your project;
- **has a sheet** (`skills/<process>/sheet.md`) that states its run mode, cost, output
  licence, styles covered and how its output is checked, so that you or an agent can choose
  a process from facts.

What it does not do:

- **It cannot listen.** Measurements catch technical defects, not bad taste: listen to every
  sound before you ship it. The plugin never claims that a sound is good.
- No voice or text-to-speech, no realistic foley or recordings yet, no adaptive music yet.
- No audio engine for your game: it makes files, your game plays them.
- It never installs anything by itself: it tells you what to install.

## Install

In Claude Code:

```
/plugin marketplace add Magistairs/The-Game-Making-Agent-Audio
/plugin install the-game-making-agent-audio@the-game-making-agent-audio
```

Then install the tools the processes use. Python 3 and Node.js are needed in both cases.

**Linux (Debian/Ubuntu)**

```sh
sudo apt install python3-mido fluidsynth ffmpeg musescore-general-soundfont-lossless
```

**Windows**

```powershell
winget install Python.Python.3.13 Gyan.FFmpeg FluidSynth.FluidSynth
python -m pip install mido
```

Then download the MuseScore_General SoundFont (MIT, parts PD or CC0) from the official
MuseScore archive:
[MuseScore_General.sf2](https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2)
into `%USERPROFILE%\soundfonts`.

**Both platforms: install plinkfx (required for sound effects)**

Ask Claude to **"Set up the audio tools"** — the `setup` skill checks everything and
prints the exact `npm ci` line for your system, using the real plugin folder (a
versioned cache path that changes on update). Run that line.

## First use

Open Claude Code in your game project and ask, in your own words:

1. **"Set up the audio tools."** The `setup` skill checks FluidSynth, ffmpeg, mido, plinkfx
   and your SoundFonts, and lists what is missing with the install line for your system. A
   SoundFont must be recorded in the licence manifest before it is used: the skill asks you
   for its source, licence and credit, and records them when you agree.
2. **"Add a coin pickup sound."** The `sfx-plinkfx` skill picks a sound from the plinkfx
   catalogue and writes it to `assets/audio/` as WAV and OGG. When none fits, it writes a
   recipe of your project in `audio/sfx/` and changes it from what you hear.
3. **"Make a short calm music loop for the village."** The `music-soundfont` skill chooses
   instruments from the style, writes the song as a Python file, and renders a measured OGG
   loop.

Then listen to both, and ask for changes: the song is code, so "slower", "add a flute" or
"a darker variant for the night" are cheap edits.

## Songs as code

A song is a Python file that defines `SONG`: tempo, key, General MIDI instruments, sections
of `(pitch, beats)` patterns, and the order of the sections. An optional `MIX` sets the gain
of each instrument.

```python
SONG = {
    "tempo": 90,
    "key": "Dm",
    "instruments": {"flute": 73, "harp": 46},
    "sections": {
        "a": {"flute": [("D5", 2), ("F5", 1), ("A5", 1)],
              "harp": [(("D3", "F3", "A3"), 4)]},
    },
    "form": ["a", "a"],
}
```

Full format: [docs/score-format.md](docs/score-format.md). The song file is run as Python, so
treat it like any other code of your project.

## Scripts

The skills call these scripts; you can run them yourself too (`python` instead of `python3`
on Windows):

```sh
# Check the tools and SoundFonts for a project
python3 scripts/setup_check.py <project>

# List the plinkfx catalogue, or one of its categories
python3 scripts/sfx_plinkfx.py --list [category]

# Render a plinkfx sound effect into <project>/assets/audio/: a catalogue name, or a recipe
# .json file of the project (path relative to <project>)
python3 scripts/sfx_plinkfx.py <project> <name or recipe.json> --category ui|impact

# Render a song to an OGG loop
python3 scripts/render_music.py <project> <song.py> --soundfont <file.sf2> -o <loop.ogg>

# Measure a file; fails on a technical defect (targets in scripts/measure_targets.json)
python3 scripts/measure.py <file> --category ui|impact|music [--loop]

# Check that every audio file and SoundFont of a project has a licence entry
python3 scripts/licences.py check <project>
```

## Licences

The plugin is source-available: you may use and modify it, not redistribute it. See the [licence](LICENSE).

The licence of the audio you make depends on the process: plinkfx sounds are CC0, and music
takes the licence of the SoundFont it was rendered with. Some SoundFonts restrict the use of
the music made with them, so check before you ship. Every file and its source are listed in
your project's `audio-licences.json` ([format](docs/licence-manifest.md)).

## More

- [Product design](docs/design/product.md): goals, pillars, planned processes.
- [Process sheet format](docs/process-sheet.md).

---

Made with [The Game Making Agent](https://github.com/Magistairs/The-Game-Making-Agent).
