"""Each process renders into an empty sample project, with the real tools and SoundFont."""

import shutil

import licences
import measure
import render_music
import setup_check
import sfx_plinkfx
import tools

SOUND = "coin"  # passes the ui targets; many catalogue sounds do not (docs/design/stack.md)


def test_each_process_renders_a_measured_and_licensed_output(tmp_path):
    for name in ("plinkfx", "fluidsynth", "ffmpeg"):
        tools.require(name)  # a missing tool fails here, by its name
    soundfonts = setup_check.installed_soundfonts(tmp_path)
    fluid = [f for f in soundfonts if f.name == "FluidR3_GM.sf2"]
    assert fluid, f"test SoundFont missing. Install it with: {tools.install_line('soundfont')}"

    assert sfx_plinkfx.main([str(tmp_path), SOUND, "--category", "ui"]) == 0

    licences.add(tmp_path, fluid[0], "soundfont", "fluid-soundfont-gm", "MIT", "Frank Wen")
    shutil.copy(tools.PLUGIN_ROOT / "examples" / "night_walk.py", tmp_path / "song.py")
    args = [str(tmp_path), "song.py", "--soundfont", str(fluid[0]), "-o", "assets/audio/loop.ogg"]
    assert render_music.main(args) == 0

    audio = tmp_path / "assets" / "audio"
    for suffix in (".wav", ".ogg"):
        assert measure.main([str(audio / (SOUND + suffix)), "--category", "ui"]) == 0
    loop = audio / "loop.ogg"
    assert measure.main([str(loop), "--category", "music", "--loop"]) == 0
    assert measure.measure(loop, False, measure.load_targets())[0]["duration"] >= 8
    assert licences.main(["check", str(tmp_path)]) == 0
