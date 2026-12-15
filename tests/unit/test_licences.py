import json

import pytest

import licences


def touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    return path


def add(project, file, kind, licence, *soundfonts, attribution=""):
    args = ["add", str(project), str(file), "--kind", kind, "--source", "test", "--licence", licence]
    args += ["--attribution", attribution]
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


def test_add_records_the_category_and_the_loop_only_when_given(tmp_path):
    for name, options in (("a.wav", []), ("b.wav", ["--category", "ui", "--loop"])):
        touch(tmp_path / "assets/audio" / name)
        args = ["add", str(tmp_path), f"assets/audio/{name}", "--kind", "sfx", "--source", "test"]
        assert licences.main(args + ["--licence", "MIT"] + options) == 0

    plain, measured = licences.load(tmp_path)
    assert "category" not in plain and "loop" not in plain
    assert (measured["category"], measured["loop"]) == ("ui", True)
    assert licences.main(["check", str(tmp_path)]) == 0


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


def check_lines(project, manifest, capsys):
    """Write the manifest (a text, or the entries of "files") and return the lines of a failed check."""
    text = manifest if isinstance(manifest, str) else json.dumps({"files": manifest})
    (project / licences.MANIFEST).write_text(text, encoding="utf-8")
    assert licences.main(["check", str(project)]) == 1
    return capsys.readouterr().err.splitlines()


def entry(path, source="test", kind="sfx", licence="MIT"):
    return {"path": path, "kind": kind, "source": source, "licence": licence}


def test_check_reports_a_missing_file_except_for_a_soundfont(tmp_path, capsys):
    entries = [entry("assets/audio/gone.wav"), entry("gm.sf2", kind="soundfont")]

    assert check_lines(tmp_path, entries, capsys) == [
        "assets/audio/gone.wav: listed in audio-licences.json, file missing"
    ]


def test_check_reports_a_missing_source_file_only(tmp_path, capsys):
    sources = [
        "audio/src/gone.json",
        "gone.py",
        "https://example.com/pack.json",
        "a pack, see readme.py",
        str(tmp_path / "gone.py"),
        "plinkfx sound coin",
        "kept.py",
    ]
    touch(tmp_path / "kept.py")
    entries = [entry(f"{number}.sf2", source, "soundfont") for number, source in enumerate(sources)]

    assert check_lines(tmp_path, entries, capsys) == [
        "0.sf2: source audio/src/gone.json missing",
        "1.sf2: source gone.py missing",
    ]


@pytest.mark.parametrize("manifest", ["{", "[]", "{}", '{"files": 1}'])
def test_check_reports_a_manifest_that_is_not_a_json_list(tmp_path, capsys, manifest):
    touch(tmp_path / "assets/audio/hit.wav")

    broken, unlisted = check_lines(tmp_path, manifest, capsys)

    assert broken.startswith("audio-licences.json: ")
    assert unlisted == "assets/audio/hit.wav: no entry in audio-licences.json"


def test_check_reports_each_broken_entry_and_goes_on(tmp_path, capsys):
    entries = [
        "hit.wav",
        {"kind": "sfx"},
        {"path": 3},
        entry("gm.sf2", kind="soundfont", licence=""),
        {**entry("gm.sf3", kind="soundfont"), "soundfonts": 3},
    ]

    assert check_lines(tmp_path, entries, capsys) == [
        "audio-licences.json: files[0]: not an object",
        "audio-licences.json: files[1]: no path",
        "audio-licences.json: files[2]: no path",
        "gm.sf2: empty licence",
        "gm.sf3: soundfonts is not a list of paths",
    ]


def test_check_sorts_the_problems_by_path(tmp_path, capsys):
    touch(tmp_path / "assets/audio/b.wav")
    entries = [entry("assets/audio/c.wav"), entry("assets/audio/a.wav", licence="")]

    lines = check_lines(tmp_path, entries, capsys)

    assert [line.split(":")[0] for line in lines] == [
        "assets/audio/a.wav",
        "assets/audio/a.wav",
        "assets/audio/b.wav",
        "assets/audio/c.wav",
    ]


def shipped(project, file, *soundfonts, licence="CC0-1.0", attribution=""):
    """A file present in the project, with its entry."""
    touch(project / file)
    add(project, file, "music", licence, *soundfonts, attribution=attribution)


def credits(project, capsys, *options):
    """Return the exit code, the credit lines and the stderr lines."""
    code = licences.main(["credits", str(project), *options])
    out, err = capsys.readouterr()
    return code, out.splitlines(), err.splitlines()


def test_credits_gives_no_line_for_a_cc0_sound(tmp_path, capsys):
    shipped(tmp_path, "assets/audio/hit.ogg")

    assert credits(tmp_path, capsys) == (0, [], ["files that need no credit: 1"])


def test_credits_reports_an_empty_licence_as_a_gap(tmp_path, capsys):
    shipped(tmp_path, "assets/audio/hit.ogg", licence=" ")
    shipped(tmp_path, "assets/audio/loop.ogg", "gm.sf2")
    add(tmp_path, "gm.sf2", "soundfont", "")

    assert credits(tmp_path, capsys) == (
        1, [], [
            "files that need no credit: 0",
            "assets/audio/hit.ogg: empty licence",
            "gm.sf2: empty licence",
        ],
    )


def test_credits_names_a_loop_and_its_soundfont(tmp_path, capsys):
    project = tmp_path / "game"
    soundfont = tmp_path / "system" / "gm.sf2"
    shipped(project, "audio/loop.ogg", soundfont, attribution="A. Composer")
    add(project, soundfont, "soundfont", "MIT", attribution="Frank Wen")
    expected = ["A. Composer (CC0-1.0)", "Frank Wen (MIT)"]

    assert credits(project, capsys) == (0, expected, ["files that need no credit: 0"])
    assert credits(project, capsys, "--output", "credits.txt")[:2] == (0, [])
    assert (project / "credits.txt").read_text(encoding="utf-8").splitlines() == expected


def test_credits_gives_one_sorted_line_for_a_shared_soundfont(tmp_path, capsys):
    for name in ("b", "a"):
        shipped(tmp_path, f"assets/audio/{name}.ogg", "gm.sf2")
    shipped(tmp_path, "assets/audio/c.ogg", licence="CC-BY-4.0", attribution="Zoe")
    shipped(tmp_path, "assets/audio/d.ogg", licence="CC-BY-4.0", attribution="Ann")
    add(tmp_path, "gm.sf2", "soundfont", "MIT", attribution="Frank Wen")

    code, lines, _ = credits(tmp_path, capsys)

    assert (code, lines) == (0, ["Ann (CC-BY-4.0)", "Frank Wen (MIT)", "Zoe (CC-BY-4.0)"])


def test_credits_prints_what_it_can_and_reports_each_gap(tmp_path, capsys):
    shipped(tmp_path, "assets/audio/loop.ogg", "gone.sf2", attribution="Ann")
    touch(tmp_path / "audio/unlisted.wav")

    assert credits(tmp_path, capsys) == (
        1,
        ["Ann (CC0-1.0)"],
        [
            "files that need no credit: 0",
            "audio/unlisted.wav: no entry in audio-licences.json",
            "gone.sf2: no entry in audio-licences.json",
        ],
    )
