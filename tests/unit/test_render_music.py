"""The music render pipeline, with fakes for FluidSynth, ffmpeg and the measurement."""

from pathlib import Path

import mido
import pytest

import licences
import render_music

SONG = """
SONG = {
    "tempo": 120,
    "key": "C",
    "instruments": {"lead": 73, "bass": 33},
    "sections": {"a": {"lead": [("C5", 4)], "bass": [("C2", 4)]}},
    "form": ["a"],
}
MIX = {"bass": -6}
"""
ARGS = ["song.py", "--soundfont", "font.sf2", "-o", "assets/audio/loop.ogg"]


@pytest.fixture
def commands(monkeypatch, tmp_path):
    """Run in a sample project; record each external command and write its output file."""
    (tmp_path / "song.py").write_text(SONG, encoding="utf-8")
    (tmp_path / "font.sf2").touch()
    monkeypatch.chdir(tmp_path)
    ran, rendered = [], []

    def run(command, **kwargs):
        ran.append(command)
        if command[0] == "fluidsynth":
            stem = mido.MidiFile(command[-1])
            rendered.extend(t.name for t in stem.tracks[1:])
            Path(command[command.index("-F") + 1]).touch()
        else:
            Path(command[-1]).touch()
        return render_music.subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(render_music.tools, "require", lambda name: name)
    monkeypatch.setattr(render_music.subprocess, "run", run)
    monkeypatch.setattr(
        render_music.measure, "measure", lambda *a: ({"integrated loudness": -30.0}, False)
    )
    return ran, rendered


@pytest.mark.parametrize("measured", [0, 1])
def test_commands_and_outputs(monkeypatch, tmp_path, commands, measured):
    licences.add(tmp_path, "font.sf2", "soundfont", "a package", "MIT", "Someone")
    checked = []
    monkeypatch.setattr(render_music.measure, "main", lambda argv: checked.append(argv) or measured)

    assert render_music.main([".", *ARGS]) == measured

    ran, rendered = commands
    assert rendered == ["lead", "bass"]  # one stem per instrument
    *stems, mix, encode = ran
    assert [c[:3] for c in stems] == [["fluidsynth", "-ni", "-F"]] * 2
    wavs = [c[3] for c in stems]
    assert len(set(wavs)) == 2 and all(w.endswith(".wav") for w in wavs)
    assert [c[c.index("-O") + 1] for c in stems] == ["float"] * 2
    assert [c[-2] for c in stems] == [str(tmp_path / "font.sf2")] * 2
    assert [mix[i + 1] for i, a in enumerate(mix) if a == "-i"] == wavs
    graph = mix[mix.index("-filter_complex") + 1]
    assert "[0:a]aformat=sample_fmts=flt,volume=0dB" in graph
    assert "[1:a]aformat=sample_fmts=flt,volume=-6dB" in graph
    assert "atrim=end_sample=96000" in graph  # 4 beats at 120 BPM, at 48 kHz
    assert encode[encode.index("-c:a") + 1] == "libvorbis"
    assert encode[encode.index("-af") + 1] == "volume=12.00dB"  # -30 LUFS to the target of -18
    assert checked == [[encode[-1], "--category", "music", "--loop"]]

    # A loop that fails the measurement is neither written nor recorded.
    assert (tmp_path / "assets/audio/loop.ogg").is_file() == (measured == 0)
    entries = {e["path"]: e for e in licences.load(tmp_path)}
    assert ("assets/audio/loop.ogg" in entries) == (measured == 0)
    if measured == 0:
        assert entries["assets/audio/loop.ogg"] == {
            "path": "assets/audio/loop.ogg",
            "kind": "music",
            "source": "song.py",
            "licence": "MIT",
            "attribution": "Someone",
            "soundfonts": ["font.sf2"],
        }


def test_missing_song_names_the_full_path(tmp_path, capsys, commands):
    licences.add(tmp_path, "font.sf2", "soundfont", "a package", "MIT")

    assert render_music.main([".", "audio/missing.py", *ARGS[1:]]) == 2

    assert f"{tmp_path / 'audio/missing.py'}: no such song file" in capsys.readouterr().err


@pytest.mark.parametrize("licence", [None, " "])
def test_stops_without_a_soundfont_licence(tmp_path, capsys, commands, licence):
    if licence:
        licences.add(tmp_path, "font.sf2", "soundfont", "a package", licence)

    assert render_music.main([".", *ARGS]) == 2

    assert "font.sf2: no licence entry" in capsys.readouterr().err
    assert commands == ([], [])
    assert not (tmp_path / "assets").exists()
