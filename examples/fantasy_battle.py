"""Example song: a C minor orchestral battle loop for a fantasy RPG fight. Format: docs/score-format.md.

Galloping strings, a cello ostinato and timpani drive a horn theme, then a trumpet answer
over choir and held horns. The last bar sits on G7 to lead back to C minor.
Rendered to fantasy_battle.ogg through MuseScore_General (see audio-licences.json)."""

CM = ("C4", "Eb4", "G4")
AB = ("Ab3", "C4", "Eb4")
BB = ("Bb3", "D4", "F4")
G = ("G3", "B3", "D4")
FM = ("F3", "Ab3", "C4")

PROGRESSION_A = [CM, CM, AB, BB, CM, CM, AB, G]
PROGRESSION_B = [AB, BB, CM, CM, FM, FM, G, G]


def down(note, octaves=1):
    return note[:-1] + str(int(note[-1]) - octaves)


def gallop(chord):
    """One bar of eighth-two-sixteenths, accented on the beat."""
    return [entry for _ in range(4) for entry in ((chord, 0.5, 104), (chord, 0.25, 78), (chord, 0.25, 84))]


def ostinato(chord):
    """Low root in eighths with an octave leap on the off-beats of beats 2 and 4."""
    low, high = down(chord[0], 2), down(chord[0], 1)
    return [(low, 0.5, 100), (low, 0.5, 80), (low, 0.5, 90), (high, 0.5, 90)] * 2


def timpani(chord):
    root, fifth = down(chord[0], 1), down(chord[2], 2)
    return [(root, 1, 112), (root, 0.5, 80), (root, 0.5, 86), (fifth, 1, 100), (root, 1, 92)]


def roll(chord):
    """Two beats of hits, then a crescendo sixteenth roll into the next section."""
    root = down(chord[0], 1)
    return [(root, 1, 110), (root, 1, 90)] + [(root, 0.25, 70 + 6 * i) for i in range(8)]


def hold(chord, octaves=0):
    return [(tuple(down(n, octaves) for n in chord), 4)]


def bars(chords, make):
    return [entry for chord in chords for entry in make(chord)]


HORN_THEME = [
    ("G4", 1.5), ("C5", 0.5), ("C5", 1), ("D5", 1),
    ("Eb5", 3), ("D5", 0.5), ("C5", 0.5),
    ("Ab4", 1.5), ("C5", 0.5), ("Eb5", 1), ("F5", 1),
    ("D5", 4),
    ("G4", 1.5), ("C5", 0.5), ("C5", 1), ("D5", 1),
    ("Eb5", 1), ("F5", 1), ("G5", 2),
    ("Ab5", 1.5), ("G5", 0.5), ("F5", 1), ("Eb5", 1),
    ("D5", 2), ("B4", 2),
]

TRUMPET_ANSWER = [
    ("C5", 1), ("Eb5", 1), ("Ab5", 2),
    ("F5", 1), ("D5", 1), ("Bb4", 2),
    ("C5", 0.5), ("D5", 0.5), ("Eb5", 1), ("G5", 2),
    ("G5", 1.5), ("F5", 0.5), ("Eb5", 1), ("D5", 1),
    ("C5", 1), ("F5", 1), ("Ab5", 2),
    ("G5", 1), ("F5", 1), ("Eb5", 1), ("C5", 1),
    ("D5", 1.5), ("Eb5", 0.5), ("D5", 1), ("B4", 1),
    ("G4", 1), ("B4", 1), ("D5", 1), ("F5", 1),
]

SONG = {
    "tempo": 156,
    "key": "Cm",
    "instruments": {
        "horns": {"program": 60, "velocity": 100},
        "trumpet": {"program": 56, "velocity": 96},
        "strings": 48,
        "cellos": 42,
        "choir": {"program": 52, "velocity": 72},
        "timpani": 47,
    },
    "sections": {
        "theme": {
            "horns": HORN_THEME,
            "strings": bars(PROGRESSION_A, gallop),
            "cellos": bars(PROGRESSION_A, ostinato),
            "timpani": bars(PROGRESSION_A[:-1], timpani) + roll(PROGRESSION_A[-1]),
        },
        "answer": {
            "trumpet": TRUMPET_ANSWER,
            "horns": bars(PROGRESSION_B, lambda c: hold(c, 1)),
            "choir": bars(PROGRESSION_B, hold),
            "strings": bars(PROGRESSION_B, gallop),
            "cellos": bars(PROGRESSION_B, ostinato),
            "timpani": bars(PROGRESSION_B[:-1], timpani) + roll(PROGRESSION_B[-1]),
        },
    },
    "form": ["theme", "answer"],
}
MIX = {"horns": 1, "strings": -2, "choir": -4, "timpani": -2}
