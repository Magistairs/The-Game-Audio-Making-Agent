import os
import subprocess
import sys

import pytest

import tools


@pytest.mark.parametrize("platform", ["linux", "win32"])
@pytest.mark.parametrize(
    "name, suffix, install",
    [
        ("fluidsynth", ".exe", "install"),
        ("ffmpeg", ".exe", "install"),
        ("plinkfx", ".cmd", "npm ci"),
    ],
)
def test_require_returns_the_path_or_names_tool_and_install_line(
    monkeypatch, tmp_path, platform, name, suffix, install
):
    file = name + (suffix if platform == "win32" else "")
    game, installed = tmp_path / "game", tmp_path / "installed"
    for folder in (game, installed):
        folder.mkdir()
    # A tool planted in the current directory (the game project) must never be returned.
    (game / file).touch(mode=0o755)
    monkeypatch.chdir(game)
    monkeypatch.setenv("PATH", os.pathsep.join(["", ".", str(installed)]))
    monkeypatch.delenv("CLAUDE_PLUGIN_DATA", raising=False)
    monkeypatch.setattr(tools, "PLINKFX_DIR", installed)
    monkeypatch.setattr(tools.sys, "platform", platform)

    with pytest.raises(tools.MissingTool) as error:
        tools.require(name)
    assert name in str(error.value)
    assert tools.install_line(name) in str(error.value)
    assert install in tools.install_line(name)

    (installed / file).touch(mode=0o755)
    assert tools.require(name) == str(installed / file)


@pytest.mark.parametrize("platform", ["linux", "win32"])
def test_plinkfx_of_an_installed_plugin_is_in_the_data_folder_and_matches_the_lock(
    monkeypatch, tmp_path, platform
):
    file = "plinkfx.cmd" if platform == "win32" else "plinkfx"
    repository, data = tmp_path / "repository", tmp_path / "data"
    for folder in (repository, data / "node_modules" / ".bin"):
        folder.mkdir(parents=True)
        (folder / file).touch(mode=0o755)
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(data))
    monkeypatch.setattr(tools, "PLINKFX_DIR", repository)
    monkeypatch.setattr(tools.sys, "platform", platform)
    lock = (tools.PLUGIN_ROOT / "package-lock.json").read_bytes()

    # Never installed, then installed from the lock file of another version of the plugin.
    for copied in (None, lock + b" "):
        if copied:
            (data / "package-lock.json").write_bytes(copied)
        with pytest.raises(tools.MissingTool) as error:
            tools.require("plinkfx")
        line = tools.install_line("plinkfx")
        assert line in str(error.value)
        for part in ("package.json", "package-lock.json", f'npm ci --prefix "{data}"'):
            assert part in line

    (data / "package-lock.json").write_bytes(lock)
    assert tools.require("plinkfx") == str(data / "node_modules" / ".bin" / file)


@pytest.mark.skipif(sys.platform == "win32", reason="runs the Linux install line")
def test_a_failed_install_leaves_the_older_plinkfx_missing(monkeypatch, tmp_path):
    data, fake = tmp_path / "data", tmp_path / "fake"
    for folder in (data / "node_modules" / ".bin", fake):
        folder.mkdir(parents=True)
    (data / "node_modules" / ".bin" / "plinkfx").touch(mode=0o755)
    (fake / "npm").write_text("#!/bin/sh\nexit 1\n")
    (fake / "npm").chmod(0o755)
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(data))

    path = os.pathsep.join([str(fake), "/usr/bin", "/bin"])
    result = subprocess.run(["/bin/sh", "-c", tools.install_line("plinkfx")], env={"PATH": path})

    assert result.returncode != 0
    with pytest.raises(tools.MissingTool):
        tools.require("plinkfx")
