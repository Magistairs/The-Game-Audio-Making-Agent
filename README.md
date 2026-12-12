# The Game Audio Making Agent

A Claude Code plugin of processes to make the audio of a game: sound effects and music.

Each process declares how it meets the criteria of [The Game Making Agent](https://github.com/Magistairs/The-Game-Making-Agent)
(unattended-safe or human step, cost and API keys, licence of the output, styles covered,
how the output is verified), so that a tgma project can choose it. It works without tgma too.

Status: started. The focus is music (a song written as code, rendered through SoundFonts, mixed by script); sound effects go through [plinkfx](https://github.com/maximilianfeix/plinkfx). See [docs/design/product.md](docs/design/product.md).

Render a song to an OGG loop (needs FluidSynth, ffmpeg, mido and a SoundFont listed in the project's [licence manifest](docs/licence-manifest.md); skill `music-soundfont`):

    python3 scripts/render_music.py <project> <song.py> --soundfont <file.sf2> -o <loop.ogg>

Listen to an example: [fantasy.ogg](https://github.com/Magistairs/The-Game-Audio-Making-Agent/raw/main/examples/fantasy.ogg), a fantasy loop written as [examples/fantasy.py](examples/fantasy.py) and rendered through the MuseScore_General SoundFont ([licences](examples/audio-licences.json)).

Render a plinkfx sound effect into a game project, measured and with its CC0 licence recorded (skill `sfx-plinkfx`; needs `npm ci` and ffmpeg):

    python3 scripts/sfx_plinkfx.py <project> <name> --category ui|impact

Measure a file and fail on a technical defect (needs ffmpeg; targets in `scripts/measure_targets.json`):

    python3 scripts/measure.py <file> --category ui|impact|music [--loop]

Made with [The Game Making Agent](https://github.com/Magistairs/The-Game-Making-Agent).
