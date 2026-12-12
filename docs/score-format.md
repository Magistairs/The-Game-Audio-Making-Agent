# Score format

A song is a Python file that defines a dictionary named `SONG`. `scripts/score.py` turns it
into a MIDI file with one track per instrument:

```sh
python3 scripts/score.py examples/night_walk.py -o night_walk.mid
```

The file is run as Python, so it may use variables and functions to avoid repeating itself,
and it must be as trusted as any other code of the project. Full example:
[examples/night_walk.py](../examples/night_walk.py).

## Keys of `SONG`

All five are required.

| Key | Value |
|---|---|
| `tempo` | beats per minute |
| `key` | key signature: `"C"`, `"F#"`, `"Bb"`, and with `m` for minor: `"Am"`, `"C#m"` |
| `instruments` | `{name: General MIDI program}`, at most 15 entries, plus at most one [drum kit](#drums). Programs are numbered from 0 (0 is the acoustic grand piano) |
| `sections` | `{section name: {instrument name: pattern}}` |
| `form` | the section names in playing order; a name may repeat |

The key is written in the MIDI file as information: it does not transpose or change notes.

## Patterns

A pattern is a list of `(pitch, beats)` pairs, played one after the other.

| Pitch | Meaning |
|---|---|
| `"C4"`, `"F#3"`, `"Bb2"` | one note; `"C4"` is middle C (MIDI 60) |
| `("A3", "C4", "E4")` | a chord |
| `None` | a rest |

`beats` is a positive number: `1` is one beat, `0.5` half a beat, `1/3` a triplet.

The patterns of a section must all have the same length, which is the length of the section.
An instrument without a pattern in a section is silent during it.

## Drums

An instrument declared as `{"kit": program}` instead of a number is a drum kit. The program
selects the kit of the SoundFont: 0 is the standard kit.

```python
"instruments": {"bass": 33, "drums": {"kit": 0}},
"sections": {"a": {"drums": [(("kick", "hihat"), 0.5), ("hihat", 0.5), ("snare", 1)]}},
```

In its patterns a pitch is one of these names, or a note name that stands for the General
MIDI percussion number (`"C2"` is 36, the kick). Chords and rests work as for other
instruments. An unknown name is an error.

| Name | Number | Name | Number |
|---|---|---|---|
| `kick` | 36 | `low_tom` | 45 |
| `rimshot` | 37 | `mid_tom` | 47 |
| `snare` | 38 | `high_tom` | 50 |
| `clap` | 39 | `crash` | 49 |
| `hihat` (closed) | 42 | `ride` | 51 |
| `pedal_hihat` | 44 | `tambourine` | 54 |
| `open_hihat` | 46 | `cowbell` | 56 |

## Variants

`--tempo-factor` multiplies the tempo without editing the song, for example a faster version
for low health:

```sh
python3 scripts/score.py examples/night_walk.py -o night_walk_fast.mid --tempo-factor 1.25
```

## The MIDI file

- Type 1, 480 ticks per beat, one track per instrument, named after it and in the order of
  `instruments`. The first track also holds the tempo and the key.
- Each instrument has its own channel. Channel 10 (index 9), the General MIDI percussion
  channel, is used by the drum kit only.
- Every note has velocity 80: levels are set at the mix.
- The same song and options always give the same bytes.
