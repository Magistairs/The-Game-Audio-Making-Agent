"""Record and check the licence manifest of a project (format: docs/licence-manifest.md)."""

import argparse
import json
import os
import sys
from pathlib import Path

MANIFEST = "audio-licences.json"
AUDIO_DIRS = ("assets/audio", "audio")
SOUNDFONT_SUFFIXES = {".sf2", ".sf3"}
SUFFIXES = SOUNDFONT_SUFFIXES | {".wav", ".ogg", ".mp3", ".flac", ".opus", ".m4a", ".aac", ".aif", ".aiff"}


def manifest_path(project, file):
    """Relative to the project when inside it, else the file name (installed SoundFonts)."""
    root = Path(os.path.abspath(project))
    full = Path(os.path.abspath(root / file))
    return full.relative_to(root).as_posix() if full.is_relative_to(root) else full.name


def load(project):
    manifest = Path(project) / MANIFEST
    if not manifest.is_file():
        return []
    return json.loads(manifest.read_text(encoding="utf-8"))["files"]


def add(project, file, kind, source, licence, attribution="", soundfonts=()):
    """Record an entry, replacing the one with the same path."""
    entry = {
        "path": manifest_path(project, file),
        "kind": kind,
        "source": source,
        "licence": licence,
        "attribution": attribution,
    }
    if soundfonts:
        entry["soundfonts"] = [manifest_path(project, soundfont) for soundfont in soundfonts]
    entries = [e for e in load(project) if e["path"] != entry["path"]] + [entry]
    entries.sort(key=lambda e: e["path"])
    text = json.dumps({"files": entries}, indent=2, ensure_ascii=False) + "\n"
    (Path(project) / MANIFEST).write_text(text, encoding="utf-8")


def check(project):
    """Return the problems found, one line each."""
    root = Path(project)
    if not root.is_dir():
        return [f"{project}: not a folder"]
    entries = load(root)
    used = {
        path.relative_to(root).as_posix()
        for folder in AUDIO_DIRS
        for path in (root / folder).rglob("*")
        if path.suffix.lower() in SUFFIXES and path.is_file()
    }
    used.update(soundfont for e in entries for soundfont in e.get("soundfonts", ()))
    listed = {e["path"] for e in entries}
    problems = [f"{path}: no entry in {MANIFEST}" for path in sorted(used - listed)]
    problems += [f"{e['path']}: empty licence" for e in entries if not str(e.get("licence") or "").strip()]
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check").add_argument("project")
    adding = commands.add_parser("add")
    adding.add_argument("project")
    adding.add_argument("file", help="relative to the project folder, or absolute")
    adding.add_argument("--kind", required=True, choices=["sfx", "music", "soundfont"])
    adding.add_argument("--source", required=True)
    adding.add_argument("--licence", required=True)
    adding.add_argument("--attribution", default="")
    adding.add_argument("--soundfont", action="append", default=[], dest="soundfonts",
                        help="SoundFont used to render the file, repeatable")
    args = vars(parser.parse_args(argv))

    if args.pop("command") == "add":
        add(**args)
        return 0
    problems = check(args["project"])
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
