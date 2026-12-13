"""Example song: slow neo-noir synth loop (Blade Runner-like style), C minor."""

CM9 = ("C3", "G3", "Bb3", "D4", "Eb4")
AB7 = ("Ab2", "Eb3", "G3", "C4")
FM9 = ("F2", "C3", "Ab3", "G4")
GSUS, G = ("G2", "C4", "D4"), ("G2", "B3", "D4")
ROOTS = ["C2", "Ab1", "F1", "G1"]


def pulse():
    out = []
    for r in ROOTS:
        out += [(r, 0.5, 100), (r, 0.5, 60), (r, 0.5, 75), (r, 0.5, 60)] * 4
    return out


PADS = [(CM9, 8), (AB7, 8), (FM9, 8), (GSUS, 4), (G, 4)]
BAR = [("kick", 1, 110), ("hihat", 0.5, 50), ("hihat", 0.5, 40),
       ("clap", 1, 95), ("hihat", 0.5, 50), ("kick", 0.5, 80)]

SONG = {
    "tempo": 80,
    "key": "Cm",
    "instruments": {
        "lead": {"program": 62, "velocity": 85},   # synth brass 1
        "pad": {"program": 95, "velocity": 80},    # sweep pad
        "glass": {"program": 92, "velocity": 55},  # bowed glass
        "bass": 39,                                # synth bass 2
        "swell": {"program": 63, "velocity": 70},  # synth brass 2
        "drums": {"kit": 25},                      # TR-808 kit
    },
    "sections": {
        "intro": {
            "pad": PADS, "bass": pulse(),
            "glass": [("G5", 8), ("Eb5", 8), ("C5", 8), ("D5", 8)],
        },
        "theme": {
            "lead": [
                ("G4", 3), ("Bb4", 1), ("C5", 4),
                ("Eb5", 3), ("D5", 1), ("C5", 2), ("G4", 2),
                ("Ab4", 3), ("C5", 1), ("F5", 4),
                ("D5", 4), ("B4", 4),
            ],
            "pad": PADS, "bass": pulse(), "drums": BAR * 8,
        },
        "theme2": {
            "lead": [
                ("C5", 2), ("D5", 1), ("Eb5", 5),
                ("G5", 4), ("F5", 2), ("Eb5", 2),
                ("F5", 3), ("Eb5", 1), ("C5", 4),
                ("D5", 6), ("B4", 2),
            ],
            "pad": PADS, "bass": pulse(), "drums": BAR * 8,
            "swell": [(("C2", "C3"), 8), (("Ab1", "Ab2"), 8), (("F1", "F2"), 8), (("G1", "G2"), 8)],
            "glass": [("G5", 8), ("Eb5", 8), ("C5", 8), ("D5", 8)],
        },
    },
    "form": ["intro", "theme", "theme2"],
}

MIX = {"drums": -4, "glass": -6, "swell": -3, "bass": -1}
