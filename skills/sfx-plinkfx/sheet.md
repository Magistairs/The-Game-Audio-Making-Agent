# sfx-plinkfx

## Run mode

unattended, once ffmpeg and the pinned plinkfx (`npm ci`) are installed. Listening to the
result stays with the human.

## Cost and API keys

Free, no API key, no account. It renders on the machine, without network.

## Output licence

CC0-1.0: plinkfx dedicates its sounds and every file rendered from them to the public domain
(`LICENSE-SOUNDS` of the package). No credit needed.

## Styles covered

Synthesised game sound effects from the plinkfx catalogue, with a retro to casual-game
character: interface, pickups, jumps, hits, explosions, power-ups, shots, footsteps, magic,
alerts, jingles, mechanisms, world, creatures, nature, cards, vehicles, horror, farm, sci-fi
and puzzle. No recordings, no realistic foley, no voice, no music tracks.

## Output check

`scripts/measure.py` on the WAV and the OGG (true peak, loudness of the `ui` or `impact`
target from 400 ms up, leading and trailing silence, loop seam for loop sounds). A sound that
fails is not added to the project: some catalogue sounds miss these targets.
