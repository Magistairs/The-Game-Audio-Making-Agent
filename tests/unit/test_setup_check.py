import importlib
import sys

import pytest

import licences
import setup_check
import tools


class _FakeVersionInfo(tuple):
    """A tuple subclass that mimics sys.version_info with major/minor attributes."""
    def __new__(cls, major, minor, micro=0, releaselevel="final", serial=0):
        return super().__new__(cls, (major, minor, micro, releaselevel, serial))

    def __init__(self, major, minor, micro=0, releaselevel="final", serial=0):
        self.major = major
        self.minor = minor
        self.micro = micro
        self.releaselevel = releaselevel
        self.serial = serial


def test_lists_every_item_and_fails_with_install_lines_when_one_is_missing(monkeypatch, tmp_path, capsys):
    path, plinkfx, fonts, game = (tmp_path / name for name in ("path", "plinkfx", "fonts", "game"))
    for folder in (path, plinkfx, fonts, game):
        folder.mkdir()
    for tool in (path / "fluidsynth", path / "ffmpeg", path / "node", plinkfx / "plinkfx"):
        tool.touch(mode=0o755)
    monkeypatch.setenv("PATH", str(path))
    monkeypatch.setattr(tools.sys, "platform", "linux")
    monkeypatch.setattr(tools, "PLINKFX_DIR", plinkfx)
    monkeypatch.setattr(setup_check, "SOUNDFONT_DIRS", [fonts])
    monkeypatch.setattr(setup_check.importlib.util, "find_spec", lambda name: object())
    items = ("fluidsynth", "ffmpeg", "node", "plinkfx", "mido", "soundfont")

    # No SoundFont installed: the install lines, no record command.
    assert setup_check.main([str(game)]) == 1
    out = capsys.readouterr().out
    assert "soundfont: missing" in out
    assert all(line in out for line in tools.INSTALL_LINES["soundfont"])
    assert "record one" not in out

    # A SoundFont without a licence entry does not count: the record command, no install lines.
    (fonts / "gm.sf2").touch()
    assert setup_check.main([str(game)]) == 1
    out = capsys.readouterr().out
    assert "soundfont: missing" in out
    assert not any(line in out for line in tools.INSTALL_LINES["soundfont"])
    assert str(fonts / "gm.sf2") in out
    assert '--attribution "<credit, or empty>"' in out

    licences.add(game, fonts / "gm.sf2", "soundfont", "test", "MIT")
    assert setup_check.main([str(game)]) == 0
    assert capsys.readouterr().out.splitlines() == [f"{item}: ok" for item in items]

    (path / "ffmpeg").unlink()
    assert setup_check.main([str(game)]) == 1
    out = capsys.readouterr().out
    assert "ffmpeg: missing" in out
    assert all(line in out for line in tools.INSTALL_LINES["ffmpeg"])
    assert out.count(": ok") == len(items) - 1
    (path / "ffmpeg").touch(mode=0o755)

    # plinkfx is installed but cannot run without Node.js.
    (path / "node").unlink()
    assert setup_check.main([str(game)]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[2:6] == [
        "node: missing",
        "  Linux: sudo apt install nodejs npm",
        "  Windows: winget install OpenJS.NodeJS.LTS",
        "plinkfx: needs Node.js",
    ]
    (path / "node").touch(mode=0o755)

    (game / licences.MANIFEST).write_text("{", encoding="utf-8")
    assert setup_check.main([str(game)]) == 1
    out = capsys.readouterr().out
    assert "cannot be read" in out
    assert "plinkfx: ok" in out


def test_lists_a_soundfont_once_when_a_symlink_points_to_it(monkeypatch, tmp_path, capsys):
    fonts, game = tmp_path / "fonts", tmp_path / "game"
    for folder in (fonts, game):
        folder.mkdir()
    (fonts / "gm.sf2").touch()
    (fonts / "default-GM.sf2").symlink_to(fonts / "gm.sf2")
    monkeypatch.setattr(setup_check, "SOUNDFONT_DIRS", [fonts])

    setup_check.main([str(game)])
    lines = capsys.readouterr().out.splitlines()

    assert [line for line in lines if "installed, without a licence entry" in line] == [
        f"  installed, without a licence entry: {fonts / 'gm.sf2'}"
    ]


@pytest.mark.skipif(sys.platform == "win32", reason="Windows forbids a newline or a colon in a file name")
def test_skips_a_soundfont_whose_name_is_unsafe_in_a_shell_command(monkeypatch, tmp_path, capsys):
    fonts, game = tmp_path / "fonts", tmp_path / "game"
    for folder in (fonts, game):
        folder.mkdir()
    for name in ("$(touch x).sf2", "a\nsoundfont: ok.sf2", "plain.sf2"):
        (fonts / name).touch()
    monkeypatch.setattr(setup_check, "SOUNDFONT_DIRS", [fonts])

    setup_check.main([str(game)])
    lines = capsys.readouterr().out.splitlines()

    skipped = [line for line in lines if line.startswith(f"skipped a SoundFont in {fonts} because of its name, rename it")]
    assert len(skipped) == 2
    assert not any("$(" in line or line.startswith("soundfont: ok") for line in lines)
    assert [line for line in lines if "installed, without a licence entry" in line] == [
        f"  installed, without a licence entry: {fonts / 'plain.sf2'}"
    ]
    assert any("record one" in line for line in lines)


def test_the_credits_known_by_the_setup_skill_are_safe_in_the_record_command():
    text = (tools.PLUGIN_ROOT / "skills" / "setup" / "SKILL.md").read_text(encoding="utf-8")
    rows = [line.strip().strip("|").split("|") for line in text.splitlines() if ".sf2`" in line or "MuseScore" in line]
    values = [cell.strip() for row in rows if len(row) == 3 for cell in row[1:]]

    assert len(values) == 4
    assert not [value for value in values if any(map(setup_check.is_unsafe, value))]


def test_python_version_check_exits_on_old_version(monkeypatch, capsys):
    """setup_check.py prints 'python: too old (X.Y, needs 3.12)' and exits 1 on older Python."""
    # Fake an old Python version
    monkeypatch.setattr(sys, "version_info", _FakeVersionInfo(3, 11, 9))

    # Reload the module to trigger the version check at import time
    with pytest.raises(SystemExit) as exc_info:
        importlib.reload(setup_check)

    # Verify exit code
    assert exc_info.value.code == 1

    # Verify the error message was printed to stderr
    err = capsys.readouterr().err
    assert "python: too old (3.11, needs 3.12)" in err


def test_python_version_check_passes_on_supported_version(monkeypatch):
    """setup_check.py loads normally on Python 3.12+."""
    # Fake a supported Python version
    monkeypatch.setattr(sys, "version_info", _FakeVersionInfo(3, 12, 0))

    # Reload should not raise SystemExit
    importlib.reload(setup_check)
    # If we get here, the check passed
    assert setup_check.MIN_PYTHON == (3, 12)
