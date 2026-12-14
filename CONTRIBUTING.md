# Contributing

Maintenance is partly automated, so an answer may come from an agent.

## Report a bug or ask for a feature

[Open an issue](https://github.com/Magistairs/The-Game-Making-Agent-Audio/issues/new/choose).
For a bug, use the bug report form; for a feature, a blank issue. Report a security problem
as [SECURITY.md](SECURITY.md) says, not in an issue.

## Pull requests

Pull requests are welcome under the terms of [LICENSE](LICENSE). Its sentence on
contributions (section 5):

> Unless You explicitly state otherwise, any Contribution intentionally submitted for
> inclusion in the Work by You to the Licensor shall be under the terms and conditions of
> this License, without any additional terms or conditions.

Every change goes through an issue and a pull request.

## Run the tests

You need Python 3.12 or later with `mido` and `pytest`, and ffmpeg. From the repository root
(`python` instead of `python3` on Windows):

```sh
python3 -m pytest -q -m "not functional"
```

The functional tests render real audio and measure it:

```sh
python3 -m pytest -q -m functional
```

They also need:

- FluidSynth;
- plinkfx: Node.js, then `npm ci` in the repository;
- the FluidR3 GM SoundFont, `FluidR3_GM.sf2` (on Debian/Ubuntu,
  `sudo apt install fluid-soundfont-gm`; elsewhere, put it in a `soundfonts` folder in your
  home directory).

A missing tool makes a test fail. The tests never install it for you.
