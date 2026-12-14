"""Render a song module to an OGG loop: one FluidSynth stem per instrument, mixed by ffmpeg.

A song with LAYERS also gives one loop per layer, <output name>-<layer>.ogg, and one with
VARIANTS one loop per variant, <output name>-<variant>.ogg.

Exit code: 0 every file is written and recorded, 1 one has a defect, 2 it could not be rendered.
"""

import argparse
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import mido

import licences
import measure
import score
import setup_check
import tools

SAMPLE_RATE = 48000
# Rendered after the end of the song, then mixed back onto its start: what still rings at the
# end of the loop is heard at the next turn, and the seam does not click.
TAIL_SECONDS = 3
OGG_QUALITY = 5
# For a song with layers, loop and layers alike: the layers only sum to the loop as closely as
# Vorbis keeps each of them, so it gets its highest quality (files about 3 times larger).
LAYERED_OGG_QUALITY = 10
# Each FluidSynth process holds the whole SoundFont: this bounds the memory of a render.
MAX_PARALLEL_STEMS = 4


def run(command):
    result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise ValueError(f"{command[0]} failed:\n{result.stderr.strip()}")


def licensed_soundfonts(project):
    return [
        entry
        for entry in licences.load(project)
        if entry["kind"] == "soundfont" and str(entry.get("licence") or "").strip()
    ]


def find_soundfont(project, soundfont):
    """Return the path of the SoundFont to use.

    A path is kept as it is. A bare file name is searched in the SoundFont folders. Without
    either, the only licensed SoundFont of the manifest is used.
    """
    omitted = soundfont is None
    if omitted:
        paths = [entry["path"] for entry in licensed_soundfonts(project)]
        if len(paths) != 1:
            raise ValueError(
                f"--soundfont is needed: {licences.MANIFEST} has {len(paths)} licensed "
                f"SoundFonts: {', '.join(paths) or 'none'}"
            )
        soundfont = paths[0]
    # A file at the root of the project is a relative path, not a name to search for.
    if Path(soundfont).name == soundfont and not (project / soundfont).is_file():
        found = setup_check.installed_soundfonts(project, soundfont)
        if not found:
            folders = ", ".join(map(str, setup_check.soundfont_folders(project)))
            others = ", ".join(map(str, setup_check.installed_soundfonts(project)))
            raise ValueError(
                f"{soundfont}: no SoundFont of that name in {folders}. "
                f"SoundFonts found there: {others or 'none'}"
            )
        if len(found) > 1:
            matches = ", ".join(map(str, found))
            raise ValueError(f"{soundfont}: several SoundFonts, give a full path: {matches}")
        soundfont = found[0]
    if omitted:
        print(f"SoundFont: {project / soundfont}")
    return soundfont


def soundfont_entry(project, soundfont):
    path = licences.manifest_path(project, soundfont)
    for entry in licensed_soundfonts(project):
        if entry["path"] == path:
            return entry
    raise ValueError(
        f"{path}: no licence entry in {licences.MANIFEST}. Record it first with "
        "licences.py add ... --kind soundfont"
    )


def render_stems(midi, soundfont, folder):
    """Render each instrument track of the song to its own WAV file, and return the files."""
    conductor = [m for m in midi.tracks[0] if m.type in ("set_tempo", "key_signature")]
    tempo = next(m.tempo for m in conductor if m.type == "set_tempo")
    tail = round(mido.second2tick(TAIL_SECONDS, midi.ticks_per_beat, tempo))
    fluidsynth = tools.require("fluidsynth")
    commands, stems = [], []
    for number, track in enumerate(midi.tracks):
        end = track[-1].copy(time=track[-1].time + tail)  # end_of_track
        stem = mido.MidiFile(ticks_per_beat=midi.ticks_per_beat)
        stem.tracks += [mido.MidiTrack(conductor), mido.MidiTrack([*track[:-1], end])]
        source, wav = folder / f"stem{number}.mid", folder / f"stem{number}.wav"
        stem.save(source)
        command = [fluidsynth, "-ni", "-F", str(wav), "-O", "float", "-r", str(SAMPLE_RATE)]
        commands.append(command + [str(soundfont), str(source)])
        stems.append(wav)

    def render_stem(command, wav, track):
        run(command)
        if not wav.is_file():
            raise ValueError(f"fluidsynth wrote no audio for the instrument {track.name!r}")
        return wav

    # On a failure, map cancels the stems not started yet and the pool waits for the others.
    with ThreadPoolExecutor(min(MAX_PARALLEL_STEMS, os.cpu_count() or 1)) as pool:
        return list(pool.map(render_stem, commands, stems, midi.tracks))


def mix(stems, gains, samples, output):
    """Sum the stems with their gain in dB, cut at the loop length and wrap the tail around."""
    command = [tools.require("ffmpeg"), "-nostdin", "-v", "error"]
    for stem in stems:
        command += ["-i", str(stem)]
    graph = [
        f"[{i}:a]aformat=sample_fmts=flt,volume={gain}dB[s{i}]" for i, gain in enumerate(gains)
    ]
    inputs = "".join(f"[s{i}]" for i in range(len(stems)))
    graph += [
        f"{inputs}amix=inputs={len(stems)}:duration=longest:normalize=0,asplit[a][b]",
        f"[a]atrim=end_sample={samples}[head]",
        f"[b]atrim=start_sample={samples},asetpts=PTS-STARTPTS[tail]",
        "[head][tail]amix=inputs=2:duration=first:normalize=0[out]",
    ]
    command += ["-filter_complex", ";".join(graph), "-map", "[out]", "-c:a", "pcm_f32le"]
    run(command + [str(output)])


def encode(source, gain, output, quality):
    command = [tools.require("ffmpeg"), "-nostdin", "-v", "error", "-i", str(source)]
    command += ["-af", f"volume={gain:.2f}dB", "-c:a", "libvorbis", "-q:a", str(quality)]
    # bitexact: no random stream serial number, so the same song gives the same file.
    run(command + ["-fflags", "+bitexact", "-flags:a", "+bitexact", str(output)])


def named_outputs(output, kind, names):
    """The OGG file of each layer or variant, next to the loop."""
    path = Path(output)
    for name in names:
        # The name goes into a file name: lower case, so that two names never share a file.
        if not re.fullmatch(r"[a-z0-9_-]+", str(name)):
            raise ValueError(
                f"{kind.upper()}S: {kind} name {name!r} must only use a-z, 0-9, _ and -"
            )
    return {name: path.with_name(f"{path.stem}-{name}.ogg").as_posix() for name in names}


def check_layers(layers, instruments):
    """Refuse layers that cannot sum back to the loop."""
    score.check_layers(layers, instruments)
    if not layers:
        return
    for layer, names in layers.items():
        if not names:
            raise ValueError(f"LAYERS: layer {layer!r} has no instrument")
    left_out = set(instruments).difference(*layers.values())
    if left_out:
        raise ValueError(f"LAYERS: instruments in no layer: {sorted(left_out)}")


def render_loop(midi, soundfont, folder, gains, targets, quality):
    """Render the song to folder/loop.ogg, at the music loudness target.

    Return that file and what a layer needs to sum back to it: the stems, their levels, the
    length in samples and the overall gain.
    """
    samples = round(midi.length * SAMPLE_RATE)
    stems = render_stems(midi, soundfont, folder)
    mixed, loop = folder / "mix.wav", folder / "loop.ogg"
    levels = [gains.get(track.name, 0) for track in midi.tracks]
    mix(stems, levels, samples, mixed)
    loudness = measure.measure(mixed, False, targets)[0]["integrated loudness"]
    target = targets["categories"]["music"]["loudness_lufs"]
    volume = 0 if loudness is None else target - loudness
    encode(mixed, volume, loop, quality)
    return loop, stems, levels, samples, volume


def render(project, song, soundfont, output, destination=None):
    """Write the loop, its layers, its variants and their licence entries if all of them pass.

    With `destination`, they go to that folder instead of the project.
    Return the exit code of the measurement.
    """
    destination = destination or project
    soundfont = find_soundfont(project, soundfont)
    licence = soundfont_entry(project, soundfont)
    soundfont = project / soundfont
    if not soundfont.is_file():
        raise ValueError(f"{soundfont}: no such SoundFont")
    path = project / song
    if not path.exists():
        raise ValueError(f"{path}: no such song file (relative paths start at the project folder)")
    # The song is trusted code (docs/score-format.md): it can fail in any way.
    unloadable = f"{song}: cannot load the song"
    try:
        module = runpy.run_path(str(path))
        gains = dict(module.get("MIX", {}))
        layers = {name: list(part) for name, part in module.get("LAYERS", {}).items()}
        options = {name: dict(chosen) for name, chosen in module.get("VARIANTS", {}).items()}
    except Exception as error:
        raise ValueError(f"{unloadable} ({error!r})") from error
    if "SONG" not in module:
        raise ValueError(f"{song}: defines no SONG")

    def score_midi(where, **chosen):
        try:
            return score.render(module["SONG"], **chosen)
        except ValueError as error:
            raise ValueError(f"{where}: {error}") from error
        except Exception as error:
            raise ValueError(f"{unloadable} ({error!r})") from error

    midi = score_midi(song)
    variants = {
        name: score_midi(f"{song}: variant {name}", **chosen) for name, chosen in options.items()
    }
    instruments = [track.name for track in midi.tracks]
    unknown = gains.keys() - set(instruments)
    if unknown:
        raise ValueError(f"MIX: unknown instruments {sorted(unknown)}")
    check_layers(layers, instruments)
    layer_files = named_outputs(output, "layer", layers)
    variant_files = named_outputs(output, "variant", variants)
    both = sorted(layer_files.keys() & variant_files.keys())
    if both:
        raise ValueError(f"VARIANTS: {both[0]!r} is also a layer name: they would share a file")
    targets = measure.load_targets()

    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        quality = LAYERED_OGG_QUALITY if layer_files else OGG_QUALITY
        loop, stems, levels, samples, volume = render_loop(
            midi, soundfont, folder, gains, targets, quality
        )
        code = measure.main([str(loop), "--category", "music", "--loop"])
        if code:
            return code
        written = {output: loop}
        for number, (layer, file) in enumerate(layer_files.items()):
            part = [i for i, name in enumerate(instruments) if name in layers[layer]]
            wav, ogg = folder / f"layer{number}.wav", folder / f"layer{number}.ogg"
            mix([stems[i] for i in part], [levels[i] for i in part], samples, wav)
            encode(wav, volume, ogg, quality)  # same gain as the loop: the layers sum to it
            failures = list(measure.defects(*measure.measure(ogg, True, targets)))
            for failure in failures:
                print(f"FAIL layer {layer}: {failure}")
            if failures:
                return 1
            written[file] = ogg
        for number, (name, file) in enumerate(variant_files.items()):
            part = folder / f"variant{number}"
            part.mkdir()
            ogg = render_loop(variants[name], soundfont, part, gains, targets, OGG_QUALITY)[0]
            print(f"variant {name}:")
            code = measure.main([str(ogg), "--category", "music", "--loop"])
            if code:
                return code
            written[file] = ogg
        (destination / output).parent.mkdir(parents=True, exist_ok=True)
        for file, ogg in written.items():
            shutil.move(ogg, destination / file)

    for file in written:
        licences.add(
            destination,
            file,
            "music",
            licences.manifest_path(project, song),
            licence["licence"],
            licence.get("attribution", ""),
            [soundfont],
            # A layer is quieter than the mix by design: no category, so no loudness target.
            category="music" if file == output else None,
            loop=True,
        )
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", help="folder of the game project")
    relative = "absolute, or relative to the project folder"
    parser.add_argument(
        "song", help=f"Python file that defines SONG, optionally MIX, LAYERS, VARIANTS; {relative}"
    )
    parser.add_argument(
        "--soundfont",
        help=f"SoundFont listed in the manifest: its file name, with or without extension, or "
        f"a path, {relative}. Outside the project, the manifest matches it by file name. "
        "Optional when the manifest has one licensed SoundFont",
    )
    parser.add_argument("-o", "--output", required=True, help=f"OGG file to write; {relative}")
    args = parser.parse_args(argv)
    if not args.output.lower().endswith(".ogg"):
        parser.error("the output must be an .ogg file")

    project = Path(args.project).resolve()
    try:
        return render(project, args.song, args.soundfont, args.output)
    except (tools.MissingTool, ValueError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
