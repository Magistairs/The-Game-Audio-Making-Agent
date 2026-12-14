import pytest

import lint_score


def lint(folder, instruments, patterns, form=("a",), options=()):
    song = {
        "tempo": 120,
        "key": "Am",
        "instruments": instruments,
        "sections": {"a": patterns},
        "form": list(form),
    }
    path = folder / "song.py"
    path.write_text(f"SONG = {song!r}")
    return lint_score.main([str(path), *options])


def test_a_clean_song_has_no_finding(tmp_path, capsys):
    # The drum kit is no pitch: its low hits together are neither out of key nor a low chord.
    # A root and its fifth under C3 (power chord) are no low chord either.
    patterns = {
        "lead": [("A4", 1, 90), (("C5", "E5"), 1), ("B4", 2)],
        "bass": [(("A1", "E2"), 2), ("E2", 2)],
        "drums": [(("kick", "low_tom"), 2), (("rimshot", "clap"), 2)],
    }

    assert lint(tmp_path, {"lead": 73, "bass": 33, "drums": {"kit": 0}}, patterns) == 0
    assert capsys.readouterr().out == ""


def test_one_varied_instrument_clears_flat_velocity(tmp_path, capsys):
    patterns = {
        "lead": [("A4", 0.125, 90)] + [("A4", 0.125)] * 32,
        "pad": [("A4", 0.125)] * 33,
    }

    assert lint(tmp_path, {"lead": 73, "pad": 89}, patterns) == 0
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    "instruments, patterns, form, finding",
    [
        pytest.param(
            {"lead": 73},
            {"lead": [("A4", 1), ("C#5", 1), ("B4", 2)]},
            ["a"],
            "out of key: 25 % of the note time of `lead` is outside A minor (section a)",
            id="out of key",
        ),
        pytest.param(
            # The varied drum kit does not count.
            {"lead": 73, "pad": {"program": 89, "velocity": 70}, "drums": {"kit": 0}},
            {
                "lead": [("A4", 0.125)] * 33,
                "pad": [("A4", 0.125)] * 33,
                "drums": [("kick", 4, 100), ("kick", 0.125)],
            },
            ["a"],
            "flat velocity: every instrument with more than 32 notes has one single velocity: "
            "`lead` (33 notes at 80), `pad` (33 notes at 70) (section a)",
            id="flat velocity",
        ),
        pytest.param(
            {"bass": 33},
            {"bass": [(("E2", "G2", "B2"), 2), (("A1", "C2"), 2)]},  # a triad, a third
            ["a", "a"],  # a section played twice is still one line
            "low chords: `bass` has notes together under C3 in 4 of its chords (section a)",
            id="low chords",
        ),
        pytest.param(
            {"lead": 73, "pad": 89},
            {"lead": [("A4", 4)], "pad": [(None, 4)]},
            ["a"],
            "unused instrument: `pad` plays no note in any section of the form",
            id="unused instrument",
        ),
        pytest.param(
            # 16 equal bars: above the limit of the lead, at the one of the drum kit.
            {"lead": 73, "drums": {"kit": 0}},
            {"lead": [("A4", 4)], "drums": [("kick", 4)]},
            ["a"] * 16,
            "repeat: `lead` plays the same bar 16 times in a row, bars 1 to 16 (section a)",
            id="repeat",
        ),
    ],
)
def test_a_fault_is_one_line(tmp_path, capsys, instruments, patterns, form, finding):
    assert lint(tmp_path, instruments, patterns, form) == 1
    assert capsys.readouterr().out.splitlines() == [finding]

    assert lint(tmp_path, instruments, patterns, form, ["--report"]) == 0
    assert capsys.readouterr().out.splitlines() == [finding]
