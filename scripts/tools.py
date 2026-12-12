"""Find the external tools the scripts call, or say how to install them."""

import os
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
# npm installs plinkfx inside the plugin, pinned by package-lock.json: never take it from the PATH.
PLINKFX_DIR = PLUGIN_ROOT / "node_modules" / ".bin"

# tool: (Linux install line, Windows install line)
INSTALL_LINES = {
    "fluidsynth": ("sudo apt install fluidsynth", "winget install FluidSynth.FluidSynth"),
    "ffmpeg": ("sudo apt install ffmpeg", "winget install Gyan.FFmpeg"),
    "plinkfx": (f'npm ci --prefix "{PLUGIN_ROOT}"',) * 2,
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
