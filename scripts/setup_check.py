"""List what is needed to make audio and how to install what is missing. Installs nothing."""

import argparse
import importlib.util
import os
import sys
from pathlib import Path

import licences
import tools

# Searched besides the audio folders of the project. Windows has no standard folder: ~/soundfonts.
SOUNDFONT_DIRS = [
    Path("/usr/share/sounds/sf2"),
    Path("/usr/share/sounds/sf3"),
    Path("/usr/share/soundfonts"),
    Path.home() / "soundfonts",
]


def has_tool(name):
    try:
        tools.require(name)
    except tools.MissingTool:
        return False
    return True


def installed_soundfonts(project):
    folders = [project / folder for folder in licences.AUDIO_DIRS] + SOUNDFONT_DIRS
    return [
        path
        for folder in folders
        for path in sorted(folder.rglob("*"))
        if path.suffix.lower() in licences.SOUNDFONT_SUFFIXES and path.is_file()
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", default=".", help="folder of the game project")
    project = Path(os.path.abspath(parser.parse_args(argv).project))

    if not project.is_dir():
        parser.error(f"{project}: not a folder")

    soundfonts = installed_soundfonts(project)
    # A broken manifest must not hide the state of the tools.
    try:
        licensed = {
            entry.get("path")
            for entry in licences.load(project)
            if entry.get("kind") == "soundfont" and str(entry.get("licence") or "").strip()
        }
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"{project / licences.MANIFEST}: cannot be read ({error!r}), fix it first")
        licensed = set()
    present = {name: has_tool(name) for name in ("fluidsynth", "ffmpeg", "plinkfx")}
    present["mido"] = importlib.util.find_spec("mido") is not None
    present["soundfont"] = any(licences.manifest_path(project, f) in licensed for f in soundfonts)

    for name, found in present.items():
        print(f"{name}: {'ok' if found else 'missing'}")
        # An installed SoundFont needs a licence entry, not an install: see below.
        if not found and not (name == "soundfont" and soundfonts):
            linux, windows = tools.INSTALL_LINES[name]
            print(f"  Linux: {linux}\n  Windows: {windows}")

    if not present["soundfont"] and soundfonts:
        python = "python" if sys.platform == "win32" else "python3"
        script = tools.PLUGIN_ROOT / "scripts" / "licences.py"
        for soundfont in soundfonts:
            print(f"  installed, without a licence entry: {soundfont}")
        print(
            f'  record one: {python} "{script}" add "{project}" "<file>" --kind soundfont'
            ' --source "<where it comes from>" --licence "<its licence>"'
            ' --attribution "<credit, or empty>"'
        )
    return 0 if all(present.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
