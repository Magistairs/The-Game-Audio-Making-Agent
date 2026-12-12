# Stack

## Choice

A Claude Code plugin: skills in Markdown, scripts in **Python 3** (3.12 or later) with two
packages, **mido** (MIDI files) and **pytest** (tests). The scripts call external command-line
tools: **FluidSynth** (renders MIDI through a SoundFont into WAV), **ffmpeg** (mixes stems,
encodes OGG, measures loudness with its `ebur128` filter) and **plinkfx** (the SFX back-end,
pinned through npm).

Compared on 2026-12-12:

| Option | For | Against |
|---|---|---|
| Python + mido/pytest (chosen) | the most common language for audio scripts; mido is the usual MIDI library; pytest is well known to the model | two Python packages to install |
| Python stdlib only | nothing to install from pip | a MIDI writer of our own to maintain |
| Node/TypeScript | same language as plinkfx and web games | a build step; fewer audio scripts in the wild |

Sources: [mido](https://pypi.org/project/mido/), [pytest](https://pypi.org/project/pytest/),
[FluidSynth](https://www.fluidsynth.org/), [ffmpeg ebur128](https://ffmpeg.org/ffmpeg-filters.html#ebur128),
[plinkfx](https://github.com/maximilianfeix/plinkfx).

**What it cannot handle in the final scope:** a polished mix (effects, automation) is beyond
ffmpeg filters. Reaper is the optional back-end for that, and it is a human step.

## Toolchain

| Command | Value |
|---|---|
| install | `npm ci` (plinkfx, pinned by `package-lock.json`) |
| build | none (`null`): nothing to compile |
| test | `python3 -m pytest -q -m "not functional"` |
| headless | `python3 -m pytest -q -m functional` (renders each process in an empty sample project and measures the output) |
| capture | none (`null`): audio has nothing to screenshot |
| serve, play | none (`null`) |

Installed on the machine by the human (never by an agent; only plinkfx of an installed plugin is
installed by the setup skill, see below):

- **Linux (Debian/Ubuntu):** `sudo apt install python3-mido python3-pytest fluidsynth ffmpeg fluid-soundfont-gm`.
  The last package is the FluidR3 GM SoundFont (MIT), used by the tests.
- **Windows:** `winget install Python.Python.3.13 Gyan.FFmpeg FluidSynth.FluidSynth`, then
  `python -m pip install mido pytest`. Package IDs: unverified.
- Node.js (for `npm ci` and plinkfx).

A fresh worktree runs `npm ci`; the Python packages and the tools are system-wide.

## Where plinkfx is installed

- **Development** (checkout, worktrees, tests): `node_modules/.bin` of the repository, from
  `npm ci`.
- **Installed plugin:** `node_modules/.bin` of the plugin's persistent data folder,
  `${CLAUDE_PLUGIN_DATA}` (`~/.claude/plugins/data/<id>/`). Claude Code keeps it across plugin
  updates and by default deletes it on uninstall; `${CLAUDE_PLUGIN_ROOT}` changes on each
  update ([plugin manifest reference, environment variables](https://code.claude.com/docs/en/plugins-reference#environment-variables)).
  The setup skill copies the plugin's `package.json` and `package-lock.json` there and runs
  `npm ci`. An install whose copied lock file differs from the plugin's one counts as missing.

The variable is substituted in the text of a skill but **not** exported to the commands Claude
runs through Bash
([where each variable resolves](https://code.claude.com/docs/en/plugins-reference#where-each-variable-resolves)).

Distribution: `.claude-plugin/marketplace.json` and `plugin.json` in this repository
(`claude-plugin`); the skills are also listed on skills.sh (`other` in `distribution`), which reads them from the
repository.

## Test strategy

See [tests.md](tests.md). pytest finds tests under `tests/unit` (fast) and `tests/functional`
(needs FluidSynth, ffmpeg, plinkfx and the test SoundFont). In both, a missing required tool
makes the test fail and name the tool, never skip or pass.
`tests/conftest.py` marks every test under `tests/functional` as `functional`, so the
toolchain commands select by marker and never name a test folder.
Renders are deterministic: fixed seeds, fixed SoundFont, fixed sample rate.

## Rules for the implementer

- Scripts live in `scripts/`, skills in `skills/<process>/SKILL.md`; each process has its
  sheet in `skills/<process>/sheet.md`.
- Every external tool is called through one helper that checks it is on the PATH and gives
  the install line on failure. Never download anything while rendering.
- A skill that runs a script using plinkfx sets `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}"`
  on the command (`skills/setup/SKILL.md`): without it the script looks for the development
  install.
- Generated audio (WAV, OGG) in tests goes to a temporary folder, never into the repository.
- SoundFonts are never committed: they are installed by the human and listed with their
  licence in the licence manifest.
- Every process script records each file it produces with `licences.add`, and the SoundFonts it
  used ([licence-manifest.md](../licence-manifest.md)).

## Known pitfalls

- A test folder named in a toolchain command becomes read-only for the implementer: select
  tests with a pytest marker instead.
- Debian's Python refuses `pip install` outside a virtual environment (PEP 668): install
  mido and pytest with apt on Linux.
- On Windows, `shutil.which` searches the current directory first, even with `path=`: find
  tools through `scripts/tools.py`, which only looks in explicit absolute folders.
- `npx` downloads packages: call `node_modules/.bin/plinkfx` after `npm ci`, never `npx`.
- FluidSynth needs `-ni` (no shell, no MIDI input) and `-F <file>` to render to a file
  without an audio device.
- ffmpeg `ebur128` gives no integrated loudness under 400 ms (it reports -70 LUFS): do not pad
  short sounds, skip the loudness check under 400 ms (true peak and silence still apply).
