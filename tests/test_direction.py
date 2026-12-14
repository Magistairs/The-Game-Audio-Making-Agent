import copy
import json

import pytest

import direction

STYLE = {
    "soundfont": "font.sf2",
    "instruments": {"lead": 73, "drums": {"kit": 0, "velocity": 90}},
    "moods": {"slow": {"tempo": [70, 90], "key": "Am"}, "fast": {"tempo": [130, 150], "key": "C#m"}},
}
DIRECTION = {"styles": {"one": STYLE, "two": {**STYLE, "soundfont": "other.sf3"}}}


def write_direction(project, data):
    (project / "audio").mkdir(exist_ok=True)
    text = data if isinstance(data, str) else json.dumps(data)
    (project / "audio" / "audio-direction.json").write_text(text)


def write_song(project, tempo=80, key="Am", instruments=None):
    song = {
        "tempo": tempo,
        "key": key,
        "instruments": instruments or {"lead": 73, "drums": {"kit": 0}},
        "sections": {"a": {"lead": [("A4", 1)]}},
        "form": ["a"],
    }
    (project / "song.py").write_text(f"SONG = {song!r}")


def test_check_prints_one_line_per_style(tmp_path, capsys):
    write_direction(tmp_path, DIRECTION)

    assert direction.main(["check", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "one: SoundFont font.sf2, 2 instruments, moods slow, fast",
        "two: SoundFont other.sf3, 2 instruments, moods slow, fast",
    ]


def changed(*path, value=...):
    """DIRECTION with the value at `path` replaced, or removed without a value."""
    data = copy.deepcopy(DIRECTION)
    target = data
    for key in path[:-1]:
        target = target[key]
    if value is ...:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return data


ONE = ("styles", "one")
SLOW = (*ONE, "moods", "slow")


@pytest.mark.parametrize(
    "data, field",
    [
        ("{", "invalid JSON"),
        ({}, "styles"),
        ({**DIRECTION, "extra": 1}, "extra"),
        (changed(*ONE, "soundfont"), "styles['one']: missing key 'soundfont'"),
        (changed(*ONE, "volume", value=1), "styles['one']: unknown key 'volume'"),
        (changed(*ONE, "soundfont", value="fonts/font.sf2"), "styles['one'].soundfont"),
        (changed(*SLOW, "key"), "moods['slow']: missing key 'key'"),
        (changed(*ONE, "instruments", "lead", value=128), "instruments['lead']: program"),
        (changed(*ONE, "instruments", "lead", value="flute"), "instruments['lead']: program"),
        (changed(*ONE, "instruments", "drums", value={"kit": -1}), "instruments['drums']: program"),
        (changed(*ONE, "instruments", "lead", value=True), "instruments['lead']: program"),
        (changed(*ONE, "instruments", "lead", value={}), "instruments['lead']"),
        (changed(*ONE, "instruments", "lead", value={"program": 1, "pan": 0}), "unknown key 'pan'"),
        (
            changed(*ONE, "instruments", value={f"i{n}": n for n in range(16)}),
            "styles['one'].instruments: at most 15 instruments",
        ),
        (
            changed(*ONE, "instruments", value={"a": {"kit": 0}, "b": {"kit": 1}}),
            "styles['one'].instruments: at most one drum kit",
        ),
        (changed(*SLOW, "tempo", value=[90, 70]), "moods['slow'].tempo"),
        (changed(*SLOW, "tempo", value=[0, 70]), "moods['slow'].tempo"),
        (changed(*SLOW, "tempo", value=90), "moods['slow'].tempo"),
        (changed(*SLOW, "key", value="H"), "moods['slow'].key: unknown key 'H'"),
    ],
)
def test_check_names_the_field_of_each_problem(tmp_path, capsys, data, field):
    write_direction(tmp_path, data)

    assert direction.main(["check", str(tmp_path)]) == 1
    problems = capsys.readouterr().err.splitlines()
    assert any(field in problem for problem in problems), problems


def test_check_gives_one_line_for_each_problem_and_for_a_missing_file(tmp_path, capsys):
    assert direction.main(["check", str(tmp_path)]) == 1
    [line] = capsys.readouterr().err.splitlines()
    assert "audio-direction.json" in line

    data = changed(*SLOW, "key", value="H")
    data["styles"]["two"]["instruments"] = {"lead": 200}
    write_direction(tmp_path, data)
    assert direction.main(["check", str(tmp_path)]) == 1
    # Both styles share their moods: one bad key in each, plus one bad program.
    assert len(capsys.readouterr().err.splitlines()) == 3


def check_song(project, style="one", mood="slow"):
    return direction.main(["song", str(project), "song.py", "--style", style, "--mood", mood])


@pytest.mark.parametrize(
    "song, failed",
    [
        ({}, None),
        ({"tempo": 90, "instruments": {"lead": {"program": 73, "velocity": 40}}}, None),
        ({"instruments": {"flute": 73}}, "instruments"),
        ({"instruments": {"lead": 74}}, "instruments"),
        ({"instruments": {"drums": 0}}, "instruments"),
        ({"tempo": 91}, "tempo"),
        ({"key": "C"}, "key"),
    ],
)
def test_song_is_checked_against_the_style_and_mood(tmp_path, capsys, song, failed):
    write_direction(tmp_path, DIRECTION)
    write_song(tmp_path, **song)
    if "instruments" in song:  # the pattern must name an instrument of the song
        text = (tmp_path / "song.py").read_text()
        name = next(iter(song["instruments"]))
        (tmp_path / "song.py").write_text(text.replace("{'lead': [", f"{{{name!r}: ["))

    assert check_song(tmp_path) == (1 if failed else 0)
    lines = capsys.readouterr().out.splitlines()
    assert [line.split(":")[0] for line in lines] == [
        f"{'FAIL' if check == failed else 'ok'} {check}" for check in ("instruments", "tempo", "key")
    ]


@pytest.mark.parametrize(
    "style, mood, message",
    [
        ("three", "slow", "unknown style 'three': the file holds 'one', 'two'"),
        ("one", "sad", "unknown mood 'sad' in style 'one': it holds 'slow', 'fast'"),
    ],
)
def test_unknown_style_or_mood_lists_the_names(tmp_path, capsys, style, mood, message):
    write_direction(tmp_path, DIRECTION)
    write_song(tmp_path)

    assert check_song(tmp_path, style, mood) == 1
    assert capsys.readouterr().err.splitlines() == [message]
