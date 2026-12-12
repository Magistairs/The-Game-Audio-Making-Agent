"""Find the external tools the scripts call, and say how to install what the plugin needs."""

import os
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
# plinkfx is pinned by package-lock.json: never take it from the PATH.
# This is its folder in a development checkout; an installed plugin uses CLAUDE_PLUGIN_DATA.
PLINKFX_DIR = PLUGIN_ROOT / "node_modules" / ".bin"

# item: (Linux install line, Windows install line)
INSTALL_LINES = {
    "fluidsynth": ("sudo apt install fluidsynth", "winget install FluidSynth.FluidSynth"),
    "ffmpeg": ("sudo apt install ffmpeg", "winget install Gyan.FFmpeg"),
    "mido": ("sudo apt install python3-mido", "python -m pip install mido"),
    "soundfont": (
        "sudo apt install fluid-soundfont-gm",
        "download a .sf2 or .sf3 SoundFont into %USERPROFILE%\\soundfonts "
        "(see https://github.com/FluidSynth/fluidsynth/wiki/SoundFont)",
    ),
}


class MissingTool(Exception):
    pass


def plugin_data():
    """Return the plugin's persistent data folder, or None in a development checkout."""
    # Claude Code does not export it to Bash commands: the skills set it (docs/design/stack.md).
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    return Path(data) if data else None


def install_lines(name):
    """Return the (Linux, Windows) install lines of an item."""
    if name != "plinkfx":
        return INSTALL_LINES[name]
    data = plugin_data()
    if data is None:
        return (f'npm ci --prefix "{PLUGIN_ROOT}"',) * 2
    package, lock = PLUGIN_ROOT / "package.json", PLUGIN_ROOT / "package-lock.json"
    # The old install goes first: a failed or interrupted one must not leave an older plinkfx
    # beside the new lock file, which would look up to date.
    old = data / "node_modules"
    return (
        f'mkdir -p "{data}" && rm -rf "{old}" && cp "{package}" "{lock}" "{data}" && '
        f'npm ci --prefix "{data}"',
        f'New-Item -ItemType Directory -Force "{data}"; '
        f'Remove-Item -Recurse -Force -ErrorAction SilentlyContinue "{old}"; '
        f'Copy-Item "{package}","{lock}" "{data}"; npm ci --prefix "{data}"',
    )


def install_line(name):
    linux, windows = install_lines(name)
    return windows if sys.platform == "win32" else linux


def plinkfx_folders():
    data = plugin_data()
    if data is None:
        return [PLINKFX_DIR]
    # An install made from another lock file (before a plugin update) is not the pinned plinkfx.
    copied = data / "package-lock.json"
    if not copied.is_file() or copied.read_bytes() != (PLUGIN_ROOT / copied.name).read_bytes():
        return []
    return [data / "node_modules" / ".bin"]


def require(name):
    """Return the path of the tool, or raise MissingTool with its install line."""
    # Not shutil.which: on Windows it searches the current directory first, even with path=,
    # so a file planted in the game project would be run instead of the real tool.
    if name == "plinkfx":
        folders, suffix = plinkfx_folders(), ".cmd"
    else:
        entries = os.environ.get("PATH", "").split(os.pathsep)
        folders, suffix = [Path(e) for e in entries if os.path.isabs(e)], ".exe"
    file = name + (suffix if sys.platform == "win32" else "")
    for folder in folders:
        path = folder / file
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    raise MissingTool(f"{name} is not available. Install it with: {install_line(name)}")
