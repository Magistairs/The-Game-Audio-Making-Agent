"""Measure an audio file and fail on a technical defect.

Exit code: 0 the file passes, 1 it has a defect, 2 it could not be measured.
"""

import argparse
import array
import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import tools

TARGETS_FILE = Path(__file__).with_name("measure_targets.json")
MAX_TRUE_PEAK_DBTP = -1.0
LOUDNESS_TOLERANCE_LU = 2.0
# ebur128 measures blocks of 400 ms: a shorter file has no loudness.
MIN_LOUDNESS_S = 0.4
# The steps between neighbouring samples this close to the seam say what is normal there.
SEAM_WINDOW_S = 0.01


def load_targets():
    return json.loads(TARGETS_FILE.read_text(encoding="utf-8"))


def run_ffmpeg(path, decoded):
    """Run ebur128 on the file and decode it to 16-bit WAV; return the ffmpeg log."""
    source = "file:" + str(path)  # never read as an option or another protocol
    analysis = "ebur128=peak=sample+true:framelog=info"  # the momentary loudness is in the frame lines
    command = [tools.require("ffmpeg"), "-nostdin", "-hide_banner", "-nostats", "-i", source]
    command += ["-map", "0:a:0", "-af", analysis, "-f", "null", "-"]
    command += ["-map", "0:a:0", "-c:a", "pcm_s16le", str(decoded)]
    result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise ValueError(f"ffmpeg cannot read {path}:\n{result.stderr.strip()}")
    return result.stderr


def ebur128_value(summary, pattern):
    return float(re.search(pattern + r"\s+(\S+)", summary).group(1))


def max_momentary(log):
    """The loudest 400 ms window (BS.1770), from the frame lines ebur128 logs every 100 ms."""
    return max(float(value) for value in re.findall(r"Parsed_ebur128.*?\bM:\s*(\S+)", log))


def loudness_metric(category, loop):
    """One-shot sound effects are levelled on their loudest moment, the rest as a whole."""
    return "integrated loudness" if loop or category == "music" else "max momentary loudness"


def silence_length(samples, channels, limit):
    """Number of frames before the first sample louder than the limit."""
    first = next((i for i, s in enumerate(samples) if abs(s) > limit), len(samples))
    return first // channels


def seam(samples, channels, window):
    """For each channel: the jump from last to first sample and the largest step around it."""
    for channel in range(channels):
        data = samples[channel::channels]
        steps = [
            abs(b - a)
            for part in (data[-window:], data[:window])
            for a, b in zip(part, part[1:])
        ]
        yield abs(data[0] - data[-1]) / 32768, max(steps, default=0) / 32768


def measure(path, loop, targets):
    with tempfile.TemporaryDirectory() as folder:
        decoded = Path(folder) / "decoded.wav"
        log = run_ffmpeg(path, decoded)
        with wave.open(str(decoded), "rb") as audio:
            channels, rate = audio.getnchannels(), audio.getframerate()
            samples = array.array("h", audio.readframes(audio.getnframes()))
    if not samples:
        raise ValueError(f"{path} holds no audio")

    summary = log.rsplit("Summary:", 1)[1]
    limit = 32768 * 10 ** (targets["silence_threshold_dbfs"] / 20)
    duration = len(samples) / channels / rate
    result = {
        "duration": duration,
        "sample peak": ebur128_value(summary, r"Sample peak:\s+Peak:"),
        "true peak": ebur128_value(summary, r"True peak:\s+Peak:"),
        "integrated loudness": (
            ebur128_value(summary, r"\bI:") if duration >= MIN_LOUDNESS_S else None
        ),
        "max momentary loudness": max_momentary(log) if duration >= MIN_LOUDNESS_S else None,
        "leading silence": silence_length(samples, channels, limit) / rate,
        "trailing silence": silence_length(samples[::-1], channels, limit) / rate,
    }
    clicks = False
    if loop:
        seams = list(seam(samples, channels, round(SEAM_WINDOW_S * rate)))
        result["loop seam jump"] = max(jump for jump, _ in seams)
        clicks = any(
            jump > max(targets["loop_click_floor"], targets["loop_click_ratio"] * step)
            for jump, step in seams
        )
    return result, clicks


def defects(result, clicks, target=None, metric=None):
    """Without a target the file is a layer: quieter than the mix by design, and free to rest."""
    if result["true peak"] > MAX_TRUE_PEAK_DBTP:
        yield f"true peak: above {MAX_TRUE_PEAK_DBTP} dBTP"
    if target is None:
        if result["leading silence"] >= result["duration"]:
            yield "silence: the whole file is silent"
    else:
        loudness = result[metric]
        if loudness is not None and abs(loudness - target["loudness_lufs"]) > LOUDNESS_TOLERANCE_LU:
            yield (
                f"loudness: more than {LOUDNESS_TOLERANCE_LU} LU "
                f"from the target of {target['loudness_lufs']} LUFS"
            )
        for name in ("leading silence", "trailing silence"):
            if result[name] > target["max_silence_s"]:
                yield f"{name}: longer than {target['max_silence_s']} s"
    if clicks:
        yield "loop seam: the jump from the last sample to the first clicks"


UNITS = {
    "duration": "s",
    "sample peak": "dBFS",
    "true peak": "dBTP",
    "integrated loudness": "LUFS",
    "max momentary loudness": "LUFS",
    "leading silence": "s",
    "trailing silence": "s",
    "loop seam jump": "of full scale",
}


def main(argv=None):
    targets = load_targets()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file")
    parser.add_argument("--category", required=True, choices=targets["categories"])
    parser.add_argument("--loop", action="store_true", help="also check the loop seam")
    args = parser.parse_args(argv)

    try:
        result, clicks = measure(args.file, args.loop, targets)
    except (tools.MissingTool, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    metric = loudness_metric(args.category, args.loop)
    for name in ("integrated loudness", "max momentary loudness"):
        if name != metric:
            del result[name]
    for name, value in result.items():
        if value is None:  # only the loudness can be missing
            print(f"{name}: n/a (shorter than {MIN_LOUDNESS_S} s)")
        else:
            print(f"{name}: {value:.3f} {UNITS[name]}")
    failures = list(defects(result, clicks, targets["categories"][args.category], metric))
    for failure in failures:
        print(f"FAIL {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
