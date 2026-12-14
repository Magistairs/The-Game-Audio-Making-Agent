import re
import subprocess
import sys
from pathlib import Path

import mido
import pytest

import score

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "night_walk.py"

SONG = """
SONG = {
    "tempo": 120,
    "key": "Am",
    "instruments": {"lead": 73, "bass": 33},
    "sections": {
        "a": {"lead": [("A4", 1), (None, 1), (("C5", "E5"), 2)], "bass": [("A2", 4)]},
        "b": {"bass": [("E2", 2), ("E2", 2)]},
    },
    "form": ["a", "b", "a"],
}
"""


def render(song, out, *options):
    script = ROOT / "scripts" / "score.py"
    command = [sys.executable, script, song, "-o", out, *options]
    subprocess.run(command, check=True, stderr=subprocess.PIPE)
    return out.read_bytes()


def test_one_track_per_instrument_with_its_program_and_notes(tmp_path):
    song = tmp_path / "song.py"
    song.write_text(SONG)
    render(song, tmp_path / "out.mid")
    tracks = mido.MidiFile(tmp_path / "out.mid").tracks

    assert [track.name for track in tracks] == ["lead", "bass"]
    assert [[m.program for m in t if m.type == "program_change"] for t in tracks] == [[73], [33]]
    assert [sum(m.type == "note_on" for m in t) for t in tracks] == [6, 4]
    # Both tracks last the whole form, rests included: 3 sections of 4 beats.
    assert [sum(m.time for m in t) for t in tracks] == [12 * 480, 12 * 480]


def drum_song(pattern, **instruments):
    return {
        "tempo": 120,
        "key": "Am",
        "instruments": {"drums": {"kit": 8}, **instruments},
        "sections": {"a": {"drums": pattern}},
        "form": ["a"],
    }


def test_drum_kit_is_on_channel_10_with_its_program_and_percussion_numbers():
    pattern = [(("kick", "hihat"), 1), ("snare", 1), ("C2", 2)]
    # 15 melodic instruments still fit beside the drum kit.
    midi = score.render(drum_song(pattern, **{f"i{n}": n for n in range(15)}))
    drums, *others = midi.tracks

    assert [(m.channel, m.program) for m in drums if m.type == "program_change"] == [(9, 8)]
    assert [(m.channel, m.note) for m in drums if m.type == "note_on"] == [
        (9, 36), (9, 42), (9, 38), (9, 36),
    ]
    channels = [m.channel for t in others for m in t if m.type == "program_change"]
    assert channels == [c for c in range(16) if c != 9]
    # The tempo stays on the first track even when the drum kit is on it.
    assert any(m.type == "set_tempo" for m in drums)


def test_unknown_drum_name_fails_with_a_clear_error():
    with pytest.raises(ValueError, match="unknown drum sound 'kik'.*kick"):
        score.render(drum_song([("kik", 1)]))


def test_a_song_has_at_most_one_drum_kit():
    with pytest.raises(ValueError, match="one drum kit"):
        score.render(drum_song([("kick", 1)], more_drums={"kit": 0}))


def test_velocity_is_80_unless_the_instrument_or_the_note_sets_it():
    # A kit and a melodic instrument with their own velocity, and a plain one.
    song = drum_song(
        [("kick", 1), ("snare", 1, 127), ("kick", 2)],
        lead={"program": 73, "velocity": 60},
        bass=33,
    )
    song["instruments"]["drums"] = {"kit": 8, "velocity": 100}
    song["sections"]["a"]["lead"] = [("A4", 1), (("C5", "E5"), 1, 1), ("A4", 2)]
    song["sections"]["a"]["bass"] = [("A2", 4)]
    tracks = score.render(song).tracks

    assert [[m.velocity for m in t if m.type == "note_on"] for t in tracks] == [
        [100, 127, 100],
        [60, 1, 1, 60],
        [80],
    ]


@pytest.mark.parametrize(
    "changes, message",
    [
        (None, "SONG must be a dictionary, not list"),
        ({"tempo": ..., "form": ...}, "SONG is missing: 'tempo', 'form'"),
        ({"tempo": 0}, r"SONG\['tempo'\] must be a positive number.*, not 0"),
        ({"tempo": -90}, r"SONG\['tempo'\] .*not -90"),
        ({"tempo": "fast"}, r"SONG\['tempo'\] .*not 'fast'"),
        ({"tempo": float("nan")}, r"SONG\['tempo'\] .*not nan"),
        ({"instruments": {}}, r"SONG\['instruments'\] must be a non-empty dictionary"),
        ({"instruments": ["lead"]}, r"SONG\['instruments'\] must be a non-empty dictionary"),
        ({"sections": {}}, r"SONG\['sections'\] must be a non-empty dictionary"),
        ({"sections": []}, r"SONG\['sections'\] must be a non-empty dictionary"),
        ({"form": []}, r"SONG\['form'\] must be a non-empty list"),
        ({"form": ["a", "chorus"]}, r"SONG\['form'\]: unknown section 'chorus'.*'a'"),
        ({"form": [["a"]]}, r"SONG\['form'\]: unknown section \['a'\].*'a'"),
        ({"key": "H"}, r"SONG\['key'\]: unknown key 'H'"),
        ({"instruments": {"drums": {"kit": 128}}}, "instrument 'drums': program.*0 to 127"),
    ],
)
def test_a_structural_mistake_fails_naming_it(changes, message):
    song = drum_song([("kick", 1)])
    if changes is None:
        song = [song]
    else:
        song.update(changes)
        song = {key: value for key, value in song.items() if value is not ...}
    with pytest.raises(ValueError, match=message):
        score.render(song)


@pytest.mark.parametrize(
    "source, message",
    [
        ("TUNE = {}", "defines no SONG"),
        ("SONG = {}", "SONG is missing: 'tempo', 'key', 'instruments', 'sections', 'form'"),
        ("raise ValueError('two\\nlines')", "two lines"),
        (None, "cannot read the song file"),
    ],
)
def test_the_command_reports_a_bad_song_in_one_line(tmp_path, source, message):
    song = tmp_path / "song.py"
    if source is not None:
        song.write_text(source)
    with pytest.raises(subprocess.CalledProcessError) as error:
        render(song, tmp_path / "out.mid")

    assert error.value.returncode == 2
    [line] = error.value.stderr.decode().splitlines()
    assert line.startswith(f"{song}: {message}")
    assert not (tmp_path / "out.mid").exists()


def test_the_command_keeps_the_traceback_of_the_song_code(tmp_path):
    song = tmp_path / "song.py"
    song.write_text("open('no-such-data-file')")
    with pytest.raises(subprocess.CalledProcessError) as error:
        render(song, tmp_path / "out.mid")

    assert "Traceback" in error.value.stderr.decode()
    assert "FileNotFoundError" in error.value.stderr.decode()


@pytest.mark.parametrize("velocity", [0, 128])
def test_a_velocity_out_of_range_fails_naming_where_it_is(velocity):
    with pytest.raises(ValueError, match="section 'a', instrument 'drums': velocity.*1 to 127"):
        score.render(drum_song([("kick", 1, velocity)]))
    with pytest.raises(ValueError, match="instrument 'lead': velocity.*1 to 127"):
        score.render(drum_song([("kick", 1)], lead={"program": 73, "velocity": velocity}))


def test_example_song_renders_to_identical_bytes(tmp_path):
    first = render(EXAMPLE, tmp_path / "first.mid")
    assert render(EXAMPLE, tmp_path / "second.mid") == first


@pytest.mark.parametrize(
    "layers, message",
    [
        ('{"base": ["bass", "banjo"]}', "unknown instrument 'banjo'"),
        ('{"base": ["bass"], "top": ["lead", "bass"]}', "'bass'.*'base'.*'top'"),
    ],
)
def test_a_bad_layer_fails_naming_the_instrument(tmp_path, layers, message):
    song = tmp_path / "song.py"
    song.write_text(f"{SONG}LAYERS = {layers}\n")
    with pytest.raises(subprocess.CalledProcessError) as error:
        render(song, tmp_path / "out.mid")

    assert re.search(message, error.value.stderr.decode())
    assert not (tmp_path / "out.mid").exists()


def test_layers_do_not_change_the_midi_bytes(tmp_path):
    song = tmp_path / "layered.py"
    layers = 'LAYERS = {"base": ["keys", "bass"], "percussion": ["drums"], "lead": ["lead"]}'
    song.write_text(f"{EXAMPLE.read_text()}\n{layers}\n")

    assert render(song, tmp_path / "layered.mid") == render(EXAMPLE, tmp_path / "plain.mid")


def test_tempo_factor_and_transpose_combine_without_editing_the_song(tmp_path):
    song = tmp_path / "song.py"
    song.write_text(SONG)
    render(song, tmp_path / "fast.mid", "--tempo-factor", "1.25", "--transpose", "2")
    messages = [m for t in mido.MidiFile(tmp_path / "fast.mid").tracks for m in t]

    assert [mido.tempo2bpm(m.tempo) for m in messages if m.type == "set_tempo"] == [150]
    assert [m.note for m in messages if m.type == "note_on"][:3] == [71, 74, 78]
    assert song.read_text() == SONG


def test_transpose_shifts_pitched_notes_and_leaves_the_drums(tmp_path):
    song = tmp_path / "song.py"
    drums = drum_song([("kick", 2), ("snare", 2)], lead=73)
    drums["sections"]["a"]["lead"] = [("A4", 1), (("C5", "E5"), 3)]
    song.write_text(f"SONG = {drums!r}")
    plain = render(song, tmp_path / "plain.mid")
    assert render(song, tmp_path / "zero.mid", "--transpose", "0") == plain
    render(song, tmp_path / "down.mid", "--transpose", "-3")
    tracks = mido.MidiFile(tmp_path / "down.mid").tracks

    assert [[m.note for m in t if m.type == "note_on"] for t in tracks] == [[36, 38], [66, 69, 73]]
    assert [[m.note for m in t if m.type == "note_off"] for t in tracks] == [[36, 38], [66, 69, 73]]


@pytest.mark.parametrize("semitones", ["59", "-70"])
def test_a_note_transposed_out_of_midi_range_names_the_instrument_and_writes_nothing(
    tmp_path, semitones
):
    song = tmp_path / "song.py"
    song.write_text(SONG)
    script = ROOT / "scripts" / "score.py"
    command = [sys.executable, script, song, "-o", tmp_path / "out.mid", "--transpose", semitones]
    result = subprocess.run(command, capture_output=True, text=True)

    assert result.returncode != 0
    assert "instrument 'lead'" in result.stderr
    assert "0..127" in result.stderr
    assert not (tmp_path / "out.mid").exists()
