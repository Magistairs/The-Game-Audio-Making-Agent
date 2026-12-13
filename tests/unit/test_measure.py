import array
import math
import wave

import pytest

import measure
import tools

RATE = 48000
MUSIC = measure.load_targets()["categories"]["music"]
# A 1 kHz mono sine of amplitude a measures 20*log10(a) - 3 LUFS.
ON_TARGET = 10 ** ((MUSIC["loudness_lufs"] + 3.01) / 20)
MINUS_3_DB = 10 ** (-3 / 20)


@pytest.fixture(autouse=True)
def ffmpeg():
    tools.require("ffmpeg")  # a missing tool fails every test, with its name and install line


def sine(amplitude, seconds, freq=1000):
    return [amplitude * math.sin(2 * math.pi * freq * i / RATE) for i in range(round(seconds * RATE))]


def write_wav(path, samples):
    data = array.array("h", (round(max(-1.0, min(1.0, s)) * 32767) for s in samples))
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(data.tobytes())
    return str(path)


def test_reports_every_measure(tmp_path, capsys):
    silence = [0.0] * (RATE // 5)
    path = write_wav(tmp_path / "a.wav", silence + sine(0.5, 2) + silence[: RATE // 10])

    measure.main([path, "--category", "music", "--loop"])
    report = dict(line.split(": ", 1) for line in capsys.readouterr().out.splitlines())

    expected = {
        "duration": 2.3,
        "sample peak": -6.0,
        "true peak": -6.0,
        "integrated loudness": -9.0,
        "leading silence": 0.2,
        "trailing silence": 0.1,
        "loop seam jump": 0.0,
    }
    for name, value in expected.items():
        assert float(report[name].split()[0]) == pytest.approx(value, abs=0.5), name


@pytest.mark.parametrize(
    "category, loop, metric, failures",
    [
        ("impact", False, "max momentary loudness", []),
        ("impact", True, "integrated loudness", ["loudness"]),
        ("music", False, "integrated loudness", []),
    ],
)
def test_short_burst_is_levelled_on_its_loudest_moment(tmp_path, capsys, category, loop, metric, failures):
    # A blow and its decay: the loudest 400 ms are at -16 LUFS, the whole sound is near -19.5 LUFS.
    path = write_wav(tmp_path / "a.wav", sine(0.385, 0.1) + sine(0.135, 1.0))

    measure.main([path, "--category", category] + (["--loop"] if loop else []))

    lines = capsys.readouterr().out.splitlines()
    report = dict(line.split(": ", 1) for line in lines if not line.startswith("FAIL "))
    assert [name for name in report if "loudness" in name] == [metric]
    if not loop and category == "impact":
        assert float(report[metric].split()[0]) == pytest.approx(-16, abs=0.5)
    assert [line.split(":")[0] for line in lines if "FAIL loudness" in line] == ["FAIL " + f for f in failures]


def test_short_effect_skips_the_loudness_check(tmp_path, capsys):
    path = write_wav(tmp_path / "a.wav", sine(MINUS_3_DB, 0.1))

    assert measure.main([path, "--category", "impact"]) == 0

    assert "max momentary loudness: n/a (shorter than 0.4 s)" in capsys.readouterr().out.splitlines()


@pytest.mark.parametrize(
    "samples, failures",
    [
        pytest.param(sine(ON_TARGET, 2), [], id="clean loop"),
        # Under the 400 ms block of ebur128: far louder than the target, but not checked.
        pytest.param(sine(MINUS_3_DB, 0.1), [], id="short sound"),
        pytest.param(sine(2.0, 0.1), ["true peak"], id="short clipped sound"),
        # A bright loop has large steps between neighbours: not a click.
        pytest.param(sine(ON_TARGET * 0.7, 2, freq=8000), [], id="bright loop"),
        pytest.param(sine(2.0, 2), ["true peak", "loudness"], id="clipped sine"),
        pytest.param(sine(ON_TARGET / 2, 2), ["loudness"], id="too quiet"),
        pytest.param([0.0] * RATE + sine(ON_TARGET, 2), ["leading silence"], id="late start"),
        pytest.param(sine(ON_TARGET, 2) + [0.0] * RATE, ["trailing silence"], id="long tail"),
        # Cut a quarter period early: the last sample sits at the crest, the first at zero.
        pytest.param(sine(ON_TARGET, 2)[:-35], ["loop seam"], id="seam jump"),
    ],
)
def test_exit_code_and_failures(tmp_path, capsys, samples, failures):
    path = write_wav(tmp_path / "a.wav", samples)

    code = measure.main([path, "--category", "music", "--loop"])

    lines = capsys.readouterr().out.splitlines()
    failed = [line.removeprefix("FAIL ").split(":")[0] for line in lines if line.startswith("FAIL ")]
    assert failed == failures
    not_measured = "integrated loudness: n/a (shorter than 0.4 s)" in lines
    assert not_measured == (len(samples) < 0.4 * RATE)
    assert code == (1 if failures else 0)
