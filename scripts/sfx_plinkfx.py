"""Render a plinkfx sound into a project, measure it and record its CC0 licence.

Exit code: 0 the sound is in the project, 1 it has a defect, 2 it could not be made.
A sound that fails is not written to the project.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import licences
import measure
import tools

OUTPUT_DIR = "assets/audio"
CATEGORIES = ("ui", "impact")  # the sound effect targets of measure_targets.json
OGG_QUALITY = "6"


def run(tool, *args, folder):
    # The temporary folder as cwd: on Windows the npm shim would run a node.exe found in the cwd.
    result = subprocess.run(
        [tools.require(tool), *args], cwd=folder, capture_output=True, encoding="utf-8", errors="replace"
    )
    if result.returncode:
        raise ValueError(f"{tool} failed: {result.stderr.strip()}")
    return result.stdout


def make(project, name, category):
    with tempfile.TemporaryDirectory() as folder:
        wav, ogg = (Path(folder) / (name + suffix) for suffix in (".wav", ".ogg"))
        loop = json.loads(run("plinkfx", "show", name, folder=folder)).get("loop")
        run("plinkfx", "render", name, "-o", wav.name, folder=folder)
        # bitexact: without it, the OGG stream gets a random serial number on each run.
        run(
            "ffmpeg", "-nostdin", "-v", "error", "-i", wav.name, "-c:a", "libvorbis", "-q:a", OGG_QUALITY,
            "-fflags", "+bitexact", "-flags:a", "+bitexact", ogg.name, folder=folder,
        )
        for file in (wav, ogg):
            print(f"{file.name}:", flush=True)
            code = measure.main([str(file), "--category", category] + (["--loop"] if loop else []))
            if code:
                return code
        licences.load(project)  # a broken manifest must fail before a file is in the project
        output = Path(project) / OUTPUT_DIR
        output.mkdir(parents=True, exist_ok=True)
        for file in (wav, ogg):
            target = output / file.name
            shutil.move(file, target)
            licences.add(project, target.absolute(), "sfx", f"plinkfx sound {name}", "CC0-1.0")
            print(f"added {target}")
    return 0


def sound_name(text):
    # plinkfx also takes a file or inline JSON; only a catalogue name is CC0 for sure.
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", text):
        raise argparse.ArgumentTypeError(f"{text!r} is not a plinkfx sound name")
    return text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", help="folder of the game project")
    parser.add_argument("name", type=sound_name, help="a sound of 'plinkfx list'")
    parser.add_argument("--category", required=True, choices=CATEGORIES)
    args = parser.parse_args(argv)
    if not Path(args.project).is_dir():
        parser.error(f"{args.project}: not a folder")

    try:
        return make(args.project, args.name, args.category)
    # KeyError and TypeError: a manifest that is JSON but not in the manifest format.
    except (tools.MissingTool, ValueError, OSError, KeyError, TypeError) as error:
        print(repr(error) if isinstance(error, (KeyError, TypeError)) else error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
