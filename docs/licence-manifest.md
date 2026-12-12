# Licence manifest

A project that uses the plugin keeps `audio-licences.json` at its root: the source and licence
of every audio file and SoundFont.

```json
{
  "files": [
    {
      "path": "FluidR3_GM.sf2",
      "kind": "soundfont",
      "source": "Debian package fluid-soundfont-gm",
      "licence": "MIT",
      "attribution": "Frank Wen"
    },
    {
      "path": "assets/audio/loop.ogg",
      "kind": "music",
      "source": "audio/src/loop.py",
      "licence": "CC0-1.0",
      "attribution": "",
      "soundfonts": ["FluidR3_GM.sf2"]
    }
  ]
}
```

| Field | What it holds |
|---|---|
| `path` | relative to the project root, with `/`; only the file name for a file outside the project (an installed SoundFont) |
| `kind` | `sfx`, `music` or `soundfont` |
| `source` | where the file comes from: recipe or score, pack, URL, package |
| `licence` | its licence; never empty |
| `attribution` | the credit the licence asks for, or empty |
| `soundfonts` | only on a file rendered through SoundFonts: their `path` values |

## Commands

```sh
python3 scripts/licences.py add <project> <file> --kind music --source <text> --licence <text> \
    [--attribution <text>] [--soundfont <file>]...
python3 scripts/licences.py check <project>
```

`<file>` is absolute or relative to the project. `add` replaces the entry with the same path.

`check` exits 1, and names each problem, when:

- an audio file or SoundFont under `assets/audio/` or `audio/` has no entry;
- a SoundFont listed in an entry's `soundfonts` has no entry of its own;
- an entry has an empty licence.
