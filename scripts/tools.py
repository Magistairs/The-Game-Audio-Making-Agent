"""Find the external tools the scripts call, or say how to install them."""

import shutil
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
    path = shutil.which(name, path=str(PLINKFX_DIR) if name == "plinkfx" else None)
    if path is None:
        raise MissingTool(f"{name} is not available. Install it with: {install_line(name)}")
    return path
