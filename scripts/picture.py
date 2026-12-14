"""Draw the waveform and spectrogram of a sound, alone or against another, as a PNG.

How to read it: docs/picture.md. Exit code: 0 the picture is written, 2 it could not be.
"""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import tools

# The same rate and channel for every file: one frequency scale, up to half the rate.
RATE = 48000
SAMPLE_BYTES = 4  # f32le mono
WIDTH = 1200
WAVE_HEIGHT = 200
SPECTRUM_HEIGHT = 512
DIVIDER = 2  # between a waveform and its spectrogram
SEPARATOR = 12  # between the two files
FREQUENCY_SCALE = "log"  # or "lin"


def run_ffmpeg(args, failure):
    command = [tools.require("ffmpeg"), "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *args]
    result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace")
    if result.returncode:
        first = result.stderr.strip().partition("\n")[0]
        raise ValueError(f"{failure} ({first})")


def decode(path, raw):
    """Decode the file to raw samples and return how many there are."""
    if not Path(path).is_file():
        raise ValueError(f"{path}: no such file")
    source = "file:" + str(path)  # never read as an option or another protocol
    args = ["-i", source, "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "f32le", str(raw)]
    run_ffmpeg(args, f"{path}: ffmpeg finds no readable audio in it")
    samples = raw.stat().st_size // SAMPLE_BYTES
    if not samples:
        raise ValueError(f"{path} holds no audio")
    return samples


def picture_args(raws, length, output):
    """The ffmpeg arguments that draw each raw file, padded with silence to length samples."""
    args, chains, blocks = [], [], []
    for i, raw in enumerate(raws):
        args += ["-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", str(raw)]
        chains += [
            f"[{i}:a]apad=whole_len={length},asplit[w{i}][s{i}]",
            f"[w{i}]showwavespic=s={WIDTH}x{WAVE_HEIGHT}:colors=white:filter=peak:draw=full,"
            f"format=rgb24,pad=h={WAVE_HEIGHT + DIVIDER}:color=gray[wave{i}]",
            f"[s{i}]showspectrumpic=s={WIDTH}x{SPECTRUM_HEIGHT}:legend=0:color=magma:scale=log:"
            f"fscale={FREQUENCY_SCALE},format=rgb24[spectrum{i}]",
            f"[wave{i}][spectrum{i}]vstack[file{i}]",
        ]
        blocks.append(f"[file{i}]")
    if len(blocks) == 2:
        height = WAVE_HEIGHT + DIVIDER + SPECTRUM_HEIGHT + SEPARATOR
        chains += [f"[file0]pad=h={height}:color=gray[top]", "[top][file1]vstack[both]"]
        blocks = ["[both]"]
    args += ["-filter_complex", ";".join(chains), "-map", blocks[0]]
    return args + ["-frames:v", "1", "-c:v", "png", "-f", "image2", "-update", "1", "file:" + str(output)]


def draw(paths, output):
    """Write the picture of the files, one above the other; return the seconds its width covers."""
    with tempfile.TemporaryDirectory() as folder:
        raws = [Path(folder) / f"{i}.f32" for i in range(len(paths))]
        longest = max([decode(path, raw) for path, raw in zip(paths, raws)])
        # A whole number of samples per column keeps the waveform on the spectrogram's time axis.
        length = -(-longest // WIDTH) * WIDTH
        run_ffmpeg(picture_args(raws, length, output), f"{output}: ffmpeg cannot write the picture")
    return length / RATE


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", help="audio file to draw")
    parser.add_argument("output", help="PNG to write")
    parser.add_argument("--against", metavar="FILE", help="a second file, drawn below on the same scales")
    args = parser.parse_args(argv)

    # `picture.py before.wav after.wav` (--against forgotten) must not overwrite a sound.
    if not args.output.lower().endswith(".png"):
        print(f"{args.output}: the output must be a .png file", file=sys.stderr)
        return 2
    paths = [args.file] + ([args.against] if args.against else [])
    try:
        seconds = draw(paths, args.output)
    except (tools.MissingTool, ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 2
    print(f"{args.output}: {WIDTH} px wide = {seconds:.3f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
