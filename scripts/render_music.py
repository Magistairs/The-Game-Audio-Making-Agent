"""Render a song module to an OGG loop: one FluidSynth stem per instrument, mixed by ffmpeg.

Exit code: 0 the loop is written and recorded, 1 it has a defect, 2 it could not be rendered.
"""

import argparse
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import mido

import licences
import measure
import score
import tools

SAMPLE_RATE = 48000
# Rendered after the end of the song, then mixed back onto its start: what still rings at the
# end of the loop is heard at the next turn, and the seam does not click.
TAIL_SECONDS = 3
OGG_QUALITY = 5


def run(command):
    result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise ValueError(f"{command[0]} failed:\n{result.stderr.strip()}")


def soundfont_entry(project, soundfont):
    path = licences.manifest_path(project, soundfont)
    for entry in licences.load(project):
        licensed = str(entry.get("licence") or "").strip()
        if entry["path"] == path and entry["kind"] == "soundfont" and licensed:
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
    stems = []
    for number, track in enumerate(midi.tracks):
        end = track[-1].copy(time=track[-1].time + tail)  # end_of_track
        stem = mido.MidiFile(ticks_per_beat=midi.ticks_per_beat)
        stem.tracks += [mido.MidiTrack(conductor), mido.MidiTrack([*track[:-1], end])]
        source, wav = folder / f"stem{number}.mid", folder / f"stem{number}.wav"
        stem.save(source)
        command = [fluidsynth, "-ni", "-F", str(wav), "-O", "float", "-r", str(SAMPLE_RATE)]
        run(command + [str(soundfont), str(source)])
        if not wav.is_file():
            raise ValueError(f"fluidsynth wrote no audio for the instrument {track.name!r}")
        stems.append(wav)
    return stems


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


def encode(source, gain, output):
    command = [tools.require("ffmpeg"), "-nostdin", "-v", "error", "-i", str(source)]
    command += ["-af", f"volume={gain:.2f}dB", "-c:a", "libvorbis", "-q:a", str(OGG_QUALITY)]
    # bitexact: no random stream serial number, so the same song gives the same file.
    run(command + ["-fflags", "+bitexact", "-flags:a", "+bitexact", str(output)])


def render(project, song, soundfont, output):
    """Write the loop and its licence entry if it passes the measurement; return its exit code."""
    licence = soundfont_entry(project, soundfont)
    soundfont = project / soundfont
    if not soundfont.is_file():
        raise ValueError(f"{soundfont}: no such SoundFont")
    path = project / song
    if not path.exists():
        raise ValueError(f"{path}: no such song file (relative paths start at the project folder)")
    try:  # the song is trusted code (docs/score-format.md): it can fail in any way
        module = runpy.run_path(str(path))
        midi = score.render(module["SONG"])
        gains = dict(module.get("MIX", {}))
    except Exception as error:
        raise ValueError(f"{song}: cannot load the song ({error!r})") from error
    instruments = [track.name for track in midi.tracks]
    unknown = gains.keys() - set(instruments)
    if unknown:
        raise ValueError(f"MIX: unknown instruments {sorted(unknown)}")
    targets = measure.load_targets()
    target = targets["categories"]["music"]["loudness_lufs"]

    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        samples = round(midi.length * SAMPLE_RATE)
        stems = render_stems(midi, soundfont, folder)
        mixed, loop = folder / "mix.wav", folder / "loop.ogg"
        mix(stems, [gains.get(name, 0) for name in instruments], samples, mixed)
        loudness = measure.measure(mixed, False, targets)[0]["integrated loudness"]
        encode(mixed, 0 if loudness is None else target - loudness, loop)
        code = measure.main([str(loop), "--category", "music", "--loop"])
        if code:
            return code
        (project / output).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(loop, project / output)

    licences.add(
        project,
        output,
        "music",
        licences.manifest_path(project, song),
        licence["licence"],
        licence.get("attribution", ""),
        [soundfont],
    )
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", help="folder of the game project")
    relative = "absolute, or relative to the project folder"
    parser.add_argument(
        "song", help=f"Python file that defines SONG, and optionally MIX; {relative}"
    )
    parser.add_argument(
        "--soundfont",
        required=True,
        help=f"SoundFont listed in the manifest; {relative}. Outside the project, "
        "the manifest matches it by file name",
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
