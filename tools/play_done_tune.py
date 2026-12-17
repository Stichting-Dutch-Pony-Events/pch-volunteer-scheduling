"""Plays the opening of Schubert's "Die Forelle" (the tune a Samsung washing machine plays
when it is done), as a "done" signal after a long job.

Run it with `python -m tools.play_done_tune` for the whole first verse (after a task of
5 minutes or more), or with `--short` for only its first two lines (a shorter task). The
script writes the melody as a small MIDI file (a music box sound) in the temp folder and
plays it with Windows' own MIDI player, so it only makes a sound on Windows; elsewhere it
prints a bell character instead.
"""
import ctypes
import sys
import tempfile
from pathlib import Path

# How long a sixteenth note lasts, in milliseconds (sets the tempo). Lower = faster.
SIXTEENTH = 160

# The General MIDI instrument, counted from 0: 10 = music box, 8 = celesta, 0 = piano.
INSTRUMENT = 10

# How loud each note is, 1-127.
VOLUME = 100

# The notes as (name, length in sixteenths), in the original key of D flat major ("b" =
# flat); "R" is a rest. The first verse (bars 6-26 of the voice part), from the
# public-domain Mutopia edition (Peters, Band I), one bar per line.
# "In einem Bächlein helle, da schoss in froher Eil / die launische Forelle vorüber wie ein
# Pfeil.": both versions start with these two lines.
FIRST_LINES = [
    ("Ab4", 2),
    ("Db5", 2), ("Db5", 2), ("F5", 2), ("F5", 2),
    ("Db5", 4), ("Ab4", 2), ("Ab4", 2),
    ("Ab4", 3), ("Ab4", 1), ("Eb5", 1), ("Db5", 1), ("C5", 1), ("Bb4", 1),
    ("Ab4", 4), ("R", 2), ("Ab4", 2),
    ("Db5", 2), ("Db5", 2), ("F5", 2), ("F5", 2),
    ("Db5", 4), ("Ab4", 2), ("Db5", 2),
    ("C5", 2), ("Bb4", 1), ("C5", 1), ("Db5", 2), ("G4", 2),
]

# The short version ends here, on "Pfeil", held a little longer.
SHORT_ENDING = [("Ab4", 8)]

# The whole verse goes on: "Pfeil. / Ich stand an dem Gestade und sah in süsser Ruh / des
# muntern Fischleins Bade im klaren Bächlein zu."
REST_OF_THE_VERSE = [
    ("Ab4", 4), ("R", 2), ("Ab4", 2),
    ("C5", 2), ("C5", 2), ("Db5", 1), ("C5", 1), ("Bb4", 1), ("C5", 1),
    ("Db5", 4), ("Ab4", 2), ("Db5", 2),
    ("C5", 2), ("C5", 2), ("C5", 1), ("Gb5", 1), ("Eb5", 1), ("C5", 1),
    ("Db5", 6), ("Db5", 2),
    ("Bb4", 2), ("Bb4", 2), ("Bb4", 2), ("Db5", 2),
    ("Db5", 4), ("Ab4", 2), ("Ab4", 2),
    ("Ab4", 3), ("Ab4", 1), ("Eb5", 2), ("C5", 2),
    ("Db5", 6), ("Db5", 2),
    ("C5", 1), ("Bb4", 1), ("Bb4", 2), ("Bb4", 1), ("Db5", 1), ("C5", 1), ("Eb5", 1),
    ("Db5", 4), ("Ab4", 2), ("Ab4", 2),
    ("Ab4", 3), ("Ab4", 1), ("Eb5", 2), ("C5", 2),
    ("Db5", 8),
]

SHORT_MELODY = FIRST_LINES + SHORT_ENDING
FULL_MELODY = FIRST_LINES + REST_OF_THE_VERSE

# Semitones above C in the same octave, per note letter.
SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# MIDI time unit: ticks per quarter note, so a sixteenth is a quarter of this.
TICKS_PER_QUARTER = 480
TICKS_PER_SIXTEENTH = TICKS_PER_QUARTER // 4


def midi_number_of(note: str) -> int:
    """The MIDI note number of a note such as "C4" (60), "A4" (69) or "Db5" (73)."""
    letter = note[0]
    octave = int(note[-1])
    semitones = SEMITONES[letter]
    if len(note) == 3 and note[1] == "b":
        semitones = semitones - 1   # a flat is one semitone lower
    return 12 * (octave + 1) + semitones


def _variable_length(number: int) -> bytes:
    """A number in MIDI's variable-length format: 7 bits per byte, highest bits first;
    every byte except the last has its top bit set ("more bytes follow").
    """
    parts = [number & 0x7F]
    number = number >> 7
    while number > 0:
        parts.insert(0, (number & 0x7F) | 0x80)
        number = number >> 7
    return bytes(parts)


def midi_file_bytes(melody: list[tuple[str, int]]) -> bytes:
    """melody as a complete MIDI file (format 0: one track)."""
    # The tempo is microseconds per quarter note.
    microseconds_per_quarter = SIXTEENTH * 4 * 1000
    track = bytearray()
    track += b"\x00\xFF\x51\x03" + microseconds_per_quarter.to_bytes(3, "big")
    track += bytes([0x00, 0xC0, INSTRUMENT])   # choose the instrument on channel 1

    # Each event starts with the time since the previous event; a rest only adds time.
    waiting = 0
    for note, sixteenths in melody:
        ticks = sixteenths * TICKS_PER_SIXTEENTH
        if note == "R":
            waiting = waiting + ticks
            continue
        number = midi_number_of(note)
        track += _variable_length(waiting) + bytes([0x90, number, VOLUME])   # note on
        track += _variable_length(ticks) + bytes([0x80, number, 0])          # note off
        waiting = 0
    track += b"\x00\xFF\x2F\x00"   # end of the track

    header = b"MThd" + (6).to_bytes(4, "big") + (0).to_bytes(2, "big")
    header += (1).to_bytes(2, "big") + TICKS_PER_QUARTER.to_bytes(2, "big")
    return header + b"MTrk" + len(track).to_bytes(4, "big") + bytes(track)


def play_done_tune(short: bool = False) -> None:
    """Write the melody (SHORT_MELODY when short, else FULL_MELODY) to a MIDI file in the
    temp folder and play it (Windows only); elsewhere print a bell character.
    """
    if sys.platform != "win32":
        print("\a", end="", flush=True)
        return

    path = Path(tempfile.gettempdir()) / "pch_done_tune.mid"
    if short:
        path.write_bytes(midi_file_bytes(SHORT_MELODY))
    else:
        path.write_bytes(midi_file_bytes(FULL_MELODY))

    # Windows' media control interface (winmm) plays MIDI files with its built-in synthesizer.
    # "wait" makes play return only when the tune is over.
    send = ctypes.windll.winmm.mciSendStringW
    send(f'open "{path}" type sequencer alias done_tune', None, 0, None)
    send("play done_tune wait", None, 0, None)
    send("close done_tune", None, 0, None)


if __name__ == "__main__":
    play_done_tune(short="--short" in sys.argv)
