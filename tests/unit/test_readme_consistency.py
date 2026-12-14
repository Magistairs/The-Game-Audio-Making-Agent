"""Tests that the README stays consistent with the code."""

import json
import re
from pathlib import Path

import tools


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
README = PLUGIN_ROOT / "README.md"
PLUGIN_JSON = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"


def test_readme_status_version_matches_plugin_json():
    """The README status line must not name a version that differs from plugin.json.
    If the status line carries no version at all, the test passes."""
    plugin_version = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))["version"]
    readme_text = README.read_text(encoding="utf-8")

    # Find the status line: "> **Status: early (X.Y.Z).**" or "> **Status: early.**"
    match = re.search(r"> \*\*Status: [^(]+(?:\(([^)]+)\))?\.", readme_text)
    assert match, "README has no status line"
    readme_version = match.group(1)

    # If no version in parentheses, that's acceptable (carries no version at all)
    if readme_version is None:
        return

    assert readme_version == plugin_version, (
        f"README status version ({readme_version}) differs from plugin.json ({plugin_version})"
    )


def test_soundfont_windows_url_in_readme():
    """The Windows soundfont install URL in tools.py must appear in README.md."""
    windows_line = tools.INSTALL_LINES["soundfont"][1]
    # Extract the URL from the Windows install line
    url_match = re.search(r"https?://[^\s]+", windows_line)
    assert url_match, "No URL found in tools.INSTALL_LINES['soundfont'] Windows line"
    url = url_match.group(0)

    readme_text = README.read_text(encoding="utf-8")
    assert url in readme_text, (
        f"URL from tools.INSTALL_LINES['soundfont'] Windows line ({url}) not found in README.md"
    )
