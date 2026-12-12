import json
import subprocess
from pathlib import Path

import pytest

import measure
import sfx_plinkfx
import tools


@pytest.mark.parametrize("measured", [0, 1])
def test_pipeline_order_and_failed_measurement(tmp_path, monkeypatch, measured):
    steps = []

    def command(args, cwd, **kwargs):
        tool = args[0]
        steps.append(f"{tool} {args[1]}" if tool == "plinkfx" else tool)
        if args[1] == "show":
            return subprocess.CompletedProcess(args, 0, stdout="{}", stderr="")
        (Path(cwd) / (args[args.index("-o") + 1] if tool == "plinkfx" else args[-1])).write_bytes(b"audio")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    def measurement(argv):
        assert not (tmp_path / "audio-licences.json").exists()
        steps.append("measure " + Path(argv[0]).suffix)
        return measured

    monkeypatch.setattr(tools, "require", lambda name: name)
    monkeypatch.setattr(subprocess, "run", command)
    monkeypatch.setattr(measure, "main", measurement)

    code = sfx_plinkfx.main([str(tmp_path), "coin", "--category", "impact"])

    rendered = ["plinkfx show", "plinkfx render", "ffmpeg", "measure .wav"]
    outputs = sorted(path.name for path in tmp_path.rglob("*") if path.is_file())
    assert code == measured
    if measured:
        assert steps == rendered
        assert outputs == []
    else:
        assert steps == rendered + ["measure .ogg"]
        assert outputs == ["audio-licences.json", "coin.ogg", "coin.wav"]
        entries = json.loads((tmp_path / "audio-licences.json").read_text())["files"]
        assert [(e["path"], e["licence"]) for e in entries] == [
            ("assets/audio/coin.ogg", "CC0-1.0"),
            ("assets/audio/coin.wav", "CC0-1.0"),
        ]
