import pytest

import tools


@pytest.mark.parametrize(
    "name, install", [("fluidsynth", "install"), ("ffmpeg", "install"), ("plinkfx", "npm ci")]
)
def test_require_returns_the_path_or_names_tool_and_install_line(monkeypatch, name, install):
    monkeypatch.setattr(tools.shutil, "which", lambda cmd, path=None: f"/found/{cmd}")
    assert tools.require(name) == f"/found/{name}"

    monkeypatch.setattr(tools.shutil, "which", lambda cmd, path=None: None)
    with pytest.raises(tools.MissingTool) as error:
        tools.require(name)
    assert name in str(error.value)
    assert tools.install_line(name) in str(error.value)
    assert install in tools.install_line(name)
