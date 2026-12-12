"""Render a song module to MIDI, one track per instrument. Format: docs/score-format.md."""

import argparse
import re
import runpy
from fractions import Fraction

import mido

TICKS_PER_BEAT = 480
VELOCITY = 80
# Channel 10 (index 9) is percussion in General MIDI: only the drum kit uses it.
DRUM_CHANNEL = 9
CHANNELS = [channel for channel in range(16) if channel != DRUM_CHANNEL]
# General MIDI percussion numbers. Keep docs/score-format.md in step.
DRUMS = {
    "kick": 36,
    "rimshot": 37,
    "snare": 38,
    "clap": 39,
    "hihat": 42,
    "pedal_hihat": 44,
    "open_hihat": 46,
    "low_tom": 45,
    "mid_tom": 47,
    "high_tom": 50,
    "crash": 49,
    "ride": 51,
    "tambourine": 54,
    "cowbell": 56,
}
SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
ACCIDENTALS = {"": 0, "#": 1, "b": -1}


def note_number(name):
    """MIDI number of a note name such as "F#3"; "C4" (middle C) is 60."""
    match = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    if not match:
        raise ValueError(f"bad note name {name!r}")
    letter, accidental, octave = match.groups()
    return (int(octave) + 1) * 12 + SEMITONES[letter] + ACCIDENTALS[accidental]


def drum_number(name):
    """MIDI number of a percussion sound, named as in DRUMS or by its note name."""
    if name in DRUMS:
        return DRUMS[name]
    try:
        return note_number(name)
    except ValueError:
        known = ", ".join(DRUMS)
        raise ValueError(f"unknown drum sound {name!r}: use a note name or {known}") from None


def exact(beats):
    """Beats as a fraction, so that three triplets of 1/3 make exactly one beat."""
    value = Fraction(beats).limit_denominator(TICKS_PER_BEAT)
    if value <= 0:
        raise ValueError(f"a duration must be a positive number of beats, not {beats!r}")
    return value


def section_lengths(song):
    lengths = {}
    for name, patterns in song["sections"].items():
        unknown = patterns.keys() - song["instruments"].keys()
        if unknown:
            raise ValueError(f"section {name!r}: unknown instruments {sorted(unknown)}")
        found = {instrument: sum(exact(b) for _, b in p) for instrument, p in patterns.items()}
        if len(set(found.values())) != 1:
            beats = {instrument: str(total) for instrument, total in found.items()}
            raise ValueError(f"section {name!r}: patterns must have the same length, got {beats}")
        lengths[name] = next(iter(found.values()))
    return lengths


def render(song, tempo_factor=1.0):
    """Return the mido.MidiFile of a song. The same input gives the same file."""
    if not tempo_factor > 0:
        raise ValueError("the tempo factor must be positive")
    instruments = song["instruments"]
    # A drum kit is declared as {"kit": program}, a melodic instrument as its program.
    kits = [name for name, program in instruments.items() if isinstance(program, dict)]
    if len(kits) > 1:
        raise ValueError(f"at most one drum kit, got {kits}")
    if len(instruments) - len(kits) > len(CHANNELS):
        raise ValueError(f"at most {len(CHANNELS)} instruments besides the drum kit")
    lengths = section_lengths(song)
    tempo = mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(song["tempo"] * tempo_factor))
    key = mido.MetaMessage("key_signature", key=song["key"])
    key.bytes()  # mido rejects an unknown key only here: fail before writing a file.

    midi = mido.MidiFile(ticks_per_beat=TICKS_PER_BEAT)
    melodic_channels = iter(CHANNELS)
    for instrument, program in instruments.items():
        if instrument in kits:
            channel, program, number = DRUM_CHANNEL, program["kit"], drum_number
        else:
            channel, number = next(melodic_channels), note_number
        track = midi.add_track(instrument)
        if len(midi.tracks) == 1:
            track.extend([tempo, key])
        track.append(mido.Message("program_change", channel=channel, program=program))
        last_tick = 0

        def add(kind, beat, note):
            nonlocal last_tick
            tick = round(beat * TICKS_PER_BEAT)
            track.append(
                mido.Message(
                    kind, channel=channel, note=note, velocity=VELOCITY, time=tick - last_tick
                )
            )
            last_tick = tick

        section_start = Fraction(0)
        for name in song["form"]:
            start = section_start
            for pitch, beats in song["sections"][name].get(instrument, []):
                end = start + exact(beats)
                if pitch is not None:
                    names = [pitch] if isinstance(pitch, str) else pitch
                    notes = [number(n) for n in names]
                    for note in notes:
                        add("note_on", start, note)
                    for note in notes:
                        add("note_off", end, note)
                start = end
            section_start += lengths[name]
        # The end of the track keeps the final rests, so that the song loops in time.
        end_tick = round(section_start * TICKS_PER_BEAT)
        track.append(mido.MetaMessage("end_of_track", time=end_tick - last_tick))
    return midi


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("song", help="Python file that defines SONG")
    parser.add_argument("-o", "--output", required=True, help="MIDI file to write")
    parser.add_argument("--tempo-factor", type=float, default=1.0, help="multiply the tempo")
    args = parser.parse_args()
    render(runpy.run_path(args.song)["SONG"], args.tempo_factor).save(args.output)


if __name__ == "__main__":
    main()
