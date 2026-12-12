"""Example song: a short A minor loop. Format: docs/score-format.md."""

# One bar (4 beats) of each chord.
AM = ("A3", "C4", "E4")
F = ("F3", "A3", "C4")
G = ("G3", "B3", "D4")


def bass(root):
    return [(root, 1.5), (root, 0.5), (None, 1), (root, 1)]


# One bar: kick on beats 1 and 3, snare on 2 and 4, hi-hat on every half beat.
# A third element is a velocity: here an accent on the first beat of the bar.
BEAT = [
    (("kick", "hihat"), 0.5, 105), ("hihat", 0.5),
    (("snare", "hihat"), 0.5), ("hihat", 0.5),
    (("kick", "hihat"), 0.5), ("hihat", 0.5),
    (("snare", "hihat"), 0.5), ("hihat", 0.5),
]


SONG = {
    "tempo": 96,
    "key": "Am",
    "instruments": {
        "lead": 73,  # flute
        "keys": {"program": 4, "velocity": 64},  # electric piano, a softer part
        "bass": 33,  # fingered bass
        "drums": {"kit": 0},  # standard kit
    },
    "sections": {
        "intro": {
            "keys": [(AM, 4), (G, 4)],
            "bass": bass("A2") + bass("G2"),
        },
        "theme": {
            "lead": [
                ("E5", 1), ("A5", 1), ("G5", 0.5), ("E5", 1.5),
                ("F5", 1), ("E5", 0.5), ("D5", 0.5), ("C5", 2),
                ("D5", 1), ("G5", 1), ("F5", 0.5), ("D5", 1.5),
                ("E5", 3), (None, 1),
            ],
            "keys": [(AM, 4), (F, 4), (G, 4), (AM, 4)],
            "bass": bass("A2") + bass("F2") + bass("G2") + bass("A2"),
            "drums": BEAT * 4,
        },
    },
    "form": ["intro", "theme", "theme"],
}
