import os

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
    monkeypatch.setattr(tools, "PLINKFX_DIR", installed)
    monkeypatch.setattr(tools.sys, "platform", platform)

    with pytest.raises(tools.MissingTool) as error:
        tools.require(name)
    assert name in str(error.value)
    assert tools.install_line(name) in str(error.value)
    assert install in tools.install_line(name)

    (installed / file).touch(mode=0o755)
    assert tools.require(name) == str(installed / file)
