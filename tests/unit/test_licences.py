import licences


def touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    return path


def add(project, file, kind, licence, *soundfonts):
    args = ["add", str(project), str(file), "--kind", kind, "--source", "test", "--licence", licence]
    for soundfont in soundfonts:
        args += ["--soundfont", str(soundfont)]
    assert licences.main(args) == 0


def test_check_passes_on_a_complete_project(tmp_path):
    project = tmp_path / "game"
    soundfont = touch(tmp_path / "system" / "gm.sf2")  # installed outside the project
    touch(project / "assets/audio/loop.ogg")
    touch(project / "audio/src/hit.WAV")
    add(project, "assets/audio/loop.ogg", "music", "CC0-1.0", soundfont)
    add(project, project / "audio/src/hit.WAV", "sfx", "MIT")
    add(project, soundfont, "soundfont", "MIT")

    assert licences.main(["check", str(project)]) == 0


def test_check_fails_on_a_missing_entry(tmp_path, capsys):
    touch(tmp_path / "assets/audio/hit.wav")
    assert licences.main(["check", str(tmp_path)]) == 1
    assert "assets/audio/hit.wav" in capsys.readouterr().err

    add(tmp_path, "assets/audio/hit.wav", "music", "MIT", "/usr/share/sounds/sf2/gm.sf2")
    assert licences.main(["check", str(tmp_path)]) == 1
    assert "gm.sf2" in capsys.readouterr().err


def test_check_fails_on_an_empty_licence(tmp_path, capsys):
    touch(tmp_path / "assets/audio/hit.wav")
    add(tmp_path, "assets/audio/hit.wav", "sfx", " ")

    assert licences.main(["check", str(tmp_path)]) == 1
    assert "assets/audio/hit.wav" in capsys.readouterr().err
