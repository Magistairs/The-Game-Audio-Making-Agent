import subprocess
from pathlib import Path

import pytest

import picture
import tools


@pytest.fixture
def ffmpeg(monkeypatch):
    """A fake ffmpeg: decoding writes the number of samples named by the input file."""
    calls = []

    def run(command, **_):
        calls.append(command)
        if "-filter_complex" not in command:
            text = Path(command[command.index("-i") + 1].removeprefix("file:")).read_text()
            if text == "video":  # no audio stream to map
                return subprocess.CompletedProcess(command, 1, "", "several\nlines\n")
            Path(command[-1]).write_bytes(bytes(int(text) * picture.SAMPLE_BYTES))
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(picture.subprocess, "run", run)
    monkeypatch.setattr(picture.tools, "require", lambda name: name)
    return calls


def sound(path, samples):
    path.write_text(str(samples))
    return str(path)


def graph(command):
    return command[command.index("-filter_complex") + 1]


def test_draws_the_waveform_above_the_spectrogram(tmp_path, ffmpeg):
    assert picture.main([sound(tmp_path / "a.wav", 2400), "out.png"]) == 0

    command = ffmpeg[-1]
    assert command[0] == "ffmpeg" and command[-1] == "file:out.png"
    assert command.count("-i") == 1
    assert "showwavespic=s=1200x200" in graph(command)
    assert "showspectrumpic=s=1200x512:legend=0" in graph(command)
    assert "[wave0][spectrum0]vstack" in graph(command)

    assert picture.main([str(tmp_path / "a.wav"), "b.wav"]) == 2  # --against forgotten
    assert ffmpeg[-1] is command


def test_against_shares_the_scales_and_the_longer_file_sets_the_width(tmp_path, ffmpeg, capsys):
    before, after = sound(tmp_path / "a.wav", 2400), sound(tmp_path / "b.wav", 95999)

    assert picture.main([before, "out.png", "--against", after]) == 0

    command = ffmpeg[-1]
    assert command.count("-i") == 2
    assert graph(command).count("apad=whole_len=96000,") == 2
    assert "[top][file1]vstack" in graph(command)
    assert "1200 px wide = 2.000 s" in capsys.readouterr().out


@pytest.mark.parametrize("content", [None, "video", "0"], ids=["missing", "no audio stream", "empty"])
def test_a_file_without_audio_is_one_line_and_exit_2(tmp_path, ffmpeg, capsys, content):
    path = tmp_path / "a.wav"
    if content:
        path.write_text(content)

    assert picture.main([str(path), "out.png"]) == 2

    error = capsys.readouterr().err
    assert str(path) in error and len(error.splitlines()) == 1


def test_missing_ffmpeg_gives_the_shared_message(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PATH", str(tmp_path))

    assert picture.main([sound(tmp_path / "a.wav", 1), "out.png"]) == 2

    assert tools.install_line("ffmpeg") in capsys.readouterr().err
