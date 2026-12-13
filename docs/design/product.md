# The Game Making Agent: Audio — product design

Current milestone: to be proposed for phase production

## Design status

| Topic | State | Note |
|---|---|---|
| Pitch | decided | |
| Comparable tools | decided | see [market.md](market.md) |
| Audience | decided | |
| Core loop | decided | |
| Pillars and anti-pillars | decided | |
| Interface | decided | |
| Main features | decided | |
| First use | decided | |
| Final scope | decided | |
| Platforms | decided | |
| First milestone | decided | |
| Test strategy | decided | |

## Pitch

A Claude Code plugin of **processes** that make a game's audio: sound effects and music.
Each process is a skill that produces audio, along with a **process sheet** that states:
whether it can run unattended or needs a human step, its cost and API keys, the licence of
its output, the styles it covers, and how its output is checked. A project, or any agent
working in it, can pick a process from these facts instead of guessing.

It is a standalone domain plugin. It does not depend on any other plugin, and nothing in
this repository refers to one, except its family name ("The Game Making Agent: Audio", id
`the-game-making-agent-audio`) and the README's closing "Made with" credit line. A
workflow plugin installed in the same project uses its skills like those of any other plugin.

## Audience

Game developers who work with Claude Code, and the agents running in their sessions
(interactive or unattended). Skill level: comfortable with a terminal. No audio
engineering knowledge is assumed. Musical taste and the final judgement stay with them.

## Core loop

- **Every sound:** pick a process from the sheets, produce the asset (or its source: a
  recipe or a score), then measure it automatically (duration, peak, loudness, silence,
  clean loop point).
- **Every PR that adds audio:** the human listens to the batch and accepts it or asks for
  changes. Edits are cheap because the source is code (for example, a faster variant for
  low health).
- **Every project:** choose the processes once, install their tools and soundfonts, then
  reuse them.

## Pillars and anti-pillars

Pillars, each checked by a test:

1. **Every process has a complete sheet.** A test fails when a process lacks a sheet or
   leaves a criterion empty.
2. **Every output is measured.** Each produced sound passes the automatic measurement
   (duration, peak, loudness, silence, loop seam) before it is committed.
3. **Licence is traced.** Each audio file and soundfont has its source and licence in a
   manifest, and a test checks it.

Anti-pillars:

1. **Never judges a sound by ear.** Agents cannot listen. The plugin never claims that a
   sound "is good": the aesthetic call is the human's.
2. **No runtime audio engine.** The plugin ships no playback or mixing library for the
   game to embed: that belongs to the game's code.

## Interface

- One skill per process (for example `sfx-synth`, `music-soundfont`), plus one entry skill
  that picks a process from the sheets.
- Scripts (pwsh or Python) render and measure. Sources (recipes, scores) and outputs live
  in the project that uses the plugin (for example `audio/src/` and `assets/audio/`).
- No agents and no hooks, so the context cost stays small.

## Main features

Planned processes (final scope):

| Kind | Process | Run mode |
|---|---|---|
| SFX | Synthesis through plinkfx (an existing plugin, see [market.md](market.md)): this process adds the sheet, a gain and silence correction, and the licence manifest | unattended |
| SFX | Processing of recordings or free packs (trim, normalise, variations) | unattended once files exist |
| SFX | BYOK generation | human step |
| Music | Song as code → MIDI → one stem per instrument through soundfonts → scripted mix and export | unattended once tools and soundfonts are installed |
| Music | Processing of BYOK or free tracks (loop cut, normalise) | unattended once files exist |
| Music | Adaptive music (layers and variants from one score) | unattended |

Plus one shared measurement tool used by every process. SFX synthesis is not rebuilt here: plinkfx already does it, with its own measurement, so this plugin's own work is the music.

**Music process.** Claude writes the song as code. The code is rendered to MIDI, then each
instrument is rendered through a soundfont, and a script mixes the stems and exports the
song. The free baseline is FluidSynth for rendering and ffmpeg for mixing. Reaper is an
optional mixing back-end of the same process (scripts or an MCP server) for users who own
it. The style comes mostly from choosing soundfonts that fit the game. A style reference
(a description of a reference track, never its melody) is a human input.

The trade-off this keeps hard: reproducible, unattended output versus audio quality. Free
soundfonts and a scripted mix are below what a human produces in a DAW.

## First use

Install the plugin, then run a setup skill. It checks the tools (FluidSynth, ffmpeg) and
that at least one soundfont is installed, with its licence recorded, and says what is
missing without installing anything. Then produce one SFX and one short loop. Target: a
first result within 15 minutes, once the tools are installed.

## Final scope

- About 6 processes (the table above) and one shared measurement tool.
- Outputs: WAV source renders and OGG (or the format the project asks for) game assets.
- Out of scope: voice and TTS, 3D or spatial audio, any runtime engine.

## Platforms

Distributed as a Claude Code plugin (`claude-plugin`), through a marketplace in this
repository. Runs on Linux and Windows. The first output target is web games (Web Audio).
The rendered files fit any engine.

## First milestone

**M1: plinkfx SFX and soundfont music.**

- In: the sheet format; the SFX process that drives plinkfx; the soundfont
  music process (FluidSynth and ffmpeg baseline) producing one loop; the shared
  measurement tool; the licence manifest; the setup skill.
- Out: Reaper back-end, BYOK processes, adaptive music, any synth of our own.
- Proves all three pillars on two real processes, one SFX and one music.

## Test strategy

- Unit tests (pwsh and Python) for the measurement tool, the sheet check and the licence
  manifest check.
- Functional test: in an empty sample project, each process produces its output, and the
  output is measured against thresholds.
- Listening is human, once per PR that touches sound.

## Invariants

None yet.

## Non-goals

- Judging how a sound sounds (see anti-pillars).
- A runtime audio engine.
- Voice, TTS and spatial audio.
- A library of ready-made sounds: existing packs enter through the processing process.
- A synthesis engine of our own for SFX: plinkfx covers it.

## Trade-offs

- **Simple mix by default.** ffmpeg sets a gain per instrument and the loudness target,
  with no effects. A polished mix needs Reaper (optional) or the human.
- **Measurement is not quality.** The measurements catch technical defects, not an ugly
  sound: every audio PR waits for a human listen.
