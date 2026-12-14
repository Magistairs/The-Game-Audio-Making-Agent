"""Find the external tools the scripts call, and say how to install what the plugin needs."""

import os
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
# npm installs plinkfx inside the plugin, pinned by package-lock.json: never take it from the PATH.
PLINKFX_DIR = PLUGIN_ROOT / "node_modules" / ".bin"

# item: (Linux install line, Windows install line)
INSTALL_LINES = {
    "fluidsynth": ("sudo apt install fluidsynth", "winget install FluidSynth.FluidSynth"),
    "ffmpeg": ("sudo apt install ffmpeg", "winget install Gyan.FFmpeg"),
    "node": ("sudo apt install nodejs npm", "winget install OpenJS.NodeJS.LTS"),
    "plinkfx": (f'npm ci --prefix "{PLUGIN_ROOT}"',) * 2,
    "mido": ("sudo apt install python3-mido", "python -m pip install mido"),
    "soundfont": (
        "sudo apt install musescore-general-soundfont-lossless",
        "download MuseScore_General into %USERPROFILE%\\soundfonts from "
        "https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2",
    ),
}


class MissingTool(Exception):
    pass


def install_line(name):
    linux, windows = INSTALL_LINES[name]
    return windows if sys.platform == "win32" else linux


def require(name):
    """Return the path of the tool, or raise MissingTool with its install line."""
    # Not shutil.which: on Windows it searches the current directory first, even with path=,
    # so a file planted in the game project would be run instead of the real tool.
    if name == "plinkfx":
        folders, suffix = [PLINKFX_DIR], ".cmd"
    else:
        entries = os.environ.get("PATH", "").split(os.pathsep)
        folders, suffix = [Path(e) for e in entries if os.path.isabs(e)], ".exe"
    file = name + (suffix if sys.platform == "win32" else "")
    for folder in folders:
        path = folder / file
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    raise MissingTool(f"{name} is not available. Install it with: {install_line(name)}")
