# Sound picture

`python3 scripts/picture.py <audio file> <output.png> [--against <other file>]`

- Each file is its waveform (white) above its spectrogram; time goes left to right on both.
- In the spectrogram, frequencies go from low (bottom, about 20 Hz) to high (top, 24 kHz), on a logarithmic scale.
- Brightness is level: black is silent, purple is quiet, orange to pale yellow is loud. In the waveform, height is level.
- With `--against`, the other file is below, on the same scales: the longer one fills the width, the shorter one ends in black.
- There are no axis labels: the command prints the seconds the width covers. Channels are mixed to mono.
