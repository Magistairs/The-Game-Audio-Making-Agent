"""The example song rendered in an empty sample project, with the real tools and SoundFont."""

import shutil

import licences
import render_music
import setup_check
import tools


def test_example_song_gives_a_measured_loop(tmp_path):
    soundfonts = setup_check.installed_soundfonts(tmp_path)
    fluid = [f for f in soundfonts if f.name == "FluidR3_GM.sf2"]
    assert fluid, f"test SoundFont missing. Install it with: {tools.install_line('soundfont')}"
    licences.add(tmp_path, fluid[0], "soundfont", "fluid-soundfont-gm", "MIT", "Frank Wen")
    shutil.copy(tools.PLUGIN_ROOT / "examples" / "night_walk.py", tmp_path / "song.py")

    args = [str(tmp_path), "song.py", "--soundfont", str(fluid[0]), "-o", "assets/audio/loop.ogg"]

    # 0 means the loop passed scripts/measure.py --category music --loop.
    assert render_music.main(args) == 0
    assert (tmp_path / "assets/audio/loop.ogg").is_file()
    assert licences.check(tmp_path) == []
