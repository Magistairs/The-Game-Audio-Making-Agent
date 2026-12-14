"""rebuild.py on a sample project: one effect from a recipe and one loop, with the real tools."""

import shutil

import rebuild
import sfx_plinkfx
import tools
from test_sample_project import render_loop, require_tools


def test_a_project_is_the_same_until_its_recipe_is_edited(tmp_path, capsys):
    fluid = require_tools(tmp_path)
    recipe = tmp_path / "audio" / "sfx" / "clash.json"
    recipe.parent.mkdir(parents=True)
    shutil.copy(tools.PLUGIN_ROOT / "examples" / "sfx" / "sword-clash.json", recipe)
    assert sfx_plinkfx.main([str(tmp_path), "audio/sfx/clash.json", "--category", "impact"]) == 0
    render_loop(tmp_path, fluid)
    capsys.readouterr()

    assert rebuild.main([str(tmp_path), "--check"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"assets/audio/{name}: same" for name in ("clash.ogg", "clash.wav", "loop.ogg")
    ]

    recipe.write_text(recipe.read_text().replace('"freq":1180', '"freq":880'))

    assert rebuild.main([str(tmp_path), "--check"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert [line.split(" (")[0] for line in lines] == [
        "assets/audio/clash.ogg: changed",
        "assets/audio/clash.wav: changed",
        "assets/audio/loop.ogg: same",
    ]
