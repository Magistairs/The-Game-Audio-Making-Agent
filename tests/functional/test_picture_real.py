"""Pictures of the committed rendered examples, drawn with the real ffmpeg."""

import struct
import subprocess

import picture
import tools

SHORT = tools.PLUGIN_ROOT / "examples" / "sword-clash.ogg"
LONG = tools.PLUGIN_ROOT / "examples" / "music" / "fantasy" / "calm.ogg"


def png_size(path):
    return struct.unpack(">II", path.read_bytes()[16:24])


def colours(path):
    command = [tools.require("ffmpeg"), "-nostdin", "-loglevel", "error", "-i", str(path)]
    command += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    pixels = subprocess.run(command, capture_output=True, check=True).stdout
    return {pixels[i : i + 3] for i in range(0, len(pixels), 3)}


def test_pictures_of_a_rendered_example(tmp_path):
    height = picture.WAVE_HEIGHT + picture.DIVIDER + picture.SPECTRUM_HEIGHT
    alone, both = tmp_path / "alone.png", tmp_path / "both.png"

    assert picture.main([str(SHORT), str(alone)]) == 0
    assert png_size(alone) == (picture.WIDTH, height)
    assert len(colours(alone)) > 16

    assert picture.main([str(SHORT), str(both), "--against", str(LONG)]) == 0
    assert png_size(both) == (picture.WIDTH, 2 * height + picture.SEPARATOR)
    assert len(colours(both)) > 16
