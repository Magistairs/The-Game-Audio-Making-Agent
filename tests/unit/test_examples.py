"""The committed examples are the models agents copy: they must still load and be licensed."""

import json
import runpy
from pathlib import Path

import pytest

import score

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
ENTRIES = json.loads((EXAMPLES / "audio-licences.json").read_text(encoding="utf-8"))["files"]
SOUNDFONT_XFAIL = pytest.mark.xfail(
    reason="an installed SoundFont is listed by file name and never committed (docs/licence-manifest.md)",
    raises=AssertionError,
    strict=True,
)


@pytest.mark.parametrize(
    "path",
    sorted(EXAMPLES.rglob("*.py")),
    ids=lambda path: path.relative_to(EXAMPLES).as_posix(),
)
def test_example_song_renders_to_midi(path, tmp_path):
    module = runpy.run_path(str(path))
    score.render(module["SONG"]).save(tmp_path / "song.mid")
    if "LAYERS" in module:
        score.check_layers(module["LAYERS"], module["SONG"]["instruments"])


def test_every_example_ogg_has_a_licence():
    licences = {entry["path"]: entry.get("licence", "").strip() for entry in ENTRIES}
    audio = [path.relative_to(EXAMPLES).as_posix() for path in EXAMPLES.rglob("*.ogg")]

    assert [path for path in sorted(audio) if not licences.get(path)] == []


@pytest.mark.parametrize(
    "entry",
    [
        pytest.param(
            entry,
            id=entry["path"],
            marks=[SOUNDFONT_XFAIL] if entry["kind"] == "soundfont" else [],
        )
        for entry in ENTRIES
    ],
)
def test_example_licence_entry_points_to_existing_files(entry):
    assert (EXAMPLES / entry["path"]).is_file()
    # A song (.py) or a recipe (.json); any other source names a package, a pack or a URL.
    if entry["source"].endswith((".py", ".json")):
        assert (EXAMPLES / entry["source"]).is_file()
