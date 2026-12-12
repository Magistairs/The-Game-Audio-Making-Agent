import licences
import setup_check
import tools


def test_lists_every_item_and_fails_with_install_lines_when_one_is_missing(monkeypatch, tmp_path, capsys):
    path, plinkfx, fonts, game = (tmp_path / name for name in ("path", "plinkfx", "fonts", "game"))
    for folder in (path, plinkfx, fonts, game):
        folder.mkdir()
    for tool in (path / "fluidsynth", path / "ffmpeg", plinkfx / "plinkfx"):
        tool.touch(mode=0o755)
    (fonts / "gm.sf2").touch()
    monkeypatch.setenv("PATH", str(path))
    monkeypatch.setattr(tools.sys, "platform", "linux")
    monkeypatch.delenv("CLAUDE_PLUGIN_DATA", raising=False)
    monkeypatch.setattr(tools, "PLINKFX_DIR", plinkfx)
    monkeypatch.setattr(setup_check, "SOUNDFONT_DIRS", [fonts])
    monkeypatch.setattr(setup_check.importlib.util, "find_spec", lambda name: object())
    items = ("fluidsynth", "ffmpeg", "plinkfx", "mido", "soundfont")

    # A SoundFont without a licence entry does not count.
    assert setup_check.main([str(game)]) == 1
    out = capsys.readouterr().out
    assert "soundfont: missing" in out
    assert all(line in out for line in tools.INSTALL_LINES["soundfont"])
    assert str(fonts / "gm.sf2") in out

    licences.add(game, fonts / "gm.sf2", "soundfont", "test", "MIT")
    assert setup_check.main([str(game)]) == 0
    assert capsys.readouterr().out.splitlines() == [f"{item}: ok" for item in items]

    (path / "ffmpeg").unlink()
    assert setup_check.main([str(game)]) == 1
    out = capsys.readouterr().out
    assert "ffmpeg: missing" in out
    assert all(line in out for line in tools.INSTALL_LINES["ffmpeg"])
    assert out.count(": ok") == len(items) - 1

    (game / licences.MANIFEST).write_text("{", encoding="utf-8")
    assert setup_check.main([str(game)]) == 1
    out = capsys.readouterr().out
    assert "cannot be read" in out
    assert "plinkfx: ok" in out
