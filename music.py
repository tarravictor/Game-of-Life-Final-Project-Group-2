"""music.py - Rules that turn simulation data into notes.  Owner: Manalili
Pure functions only: no sound playing here."""

import re
from collections import namedtuple

Note = namedtuple("Note", "midi volume pan kind")
# midi: note number (60 = middle C) | volume: 0..1 | pan: 0 left .. 1 right
# kind: "melody" or "bass"

SCALES = {
    "Pentatonic": [0, 2, 4, 7, 9],
    "Major":      [0, 2, 4, 5, 7, 9, 11],
    # add more if you like
}
MAX_NOTES = 5            # spec: cap notes per beat

# My own settings for the rules
BASE_MIDI = 60           # lowest melody note (middle C)
OCTAVES = 2              # the rows of the board are spread over 2 octaves
BASS_DROP = 24           # the bass note sits 2 octaves below the melody

# --- PR3: note names, keys, octaves, sharps and flats ---
LETTERS = ["C", "D", "E", "F", "G", "A", "B"]
SHARP_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT_NAMES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
NOTE_NAMES = SHARP_NAMES   # PR2 name, still used by older code

# semitones from C for each natural letter (C D E F G A B)
LETTER_OFFSETS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
# the semitone steps of a major scale and of a natural minor scale
MAJOR_STEPS = [0, 2, 4, 5, 7, 9, 11]
MINOR_STEPS = [0, 2, 3, 5, 7, 8, 10]

# key name -> (tonic pitch class 0..11, "major" or "minor", "sharp" or "flat")
KEYS = {
    "C major": (0, "major", "sharp"),  "G major": (7, "major", "sharp"),
    "D major": (2, "major", "sharp"),  "A major": (9, "major", "sharp"),
    "E major": (4, "major", "sharp"),  "F major": (5, "major", "flat"),
    "Bb major": (10, "major", "flat"), "Eb major": (3, "major", "flat"),
    "A minor": (9, "minor", "sharp"),  "E minor": (4, "minor", "sharp"),
    "D minor": (2, "minor", "flat"),   "G minor": (7, "minor", "flat"),
}


def _check_midi(midi):
    # a MIDI number is a whole number (True/False are not accepted)
    if isinstance(midi, bool) or not isinstance(midi, int):
        raise ValueError("MIDI note must be a whole number, got %r." % (midi,))


def _clean_key(key):
    # accept "Bb major" and also "B\u266d major" (and \u266f for sharps)
    if not isinstance(key, str):
        raise ValueError("Unknown key: %r." % (key,))
    return key.strip().replace("\u266d", "b").replace("\u266f", "#")


def note_to_midi(name):
    """'A4' -> 69, 'C#5' -> 73, 'Db5' -> 73, 'Bb3' -> 58 (also accept \u266f and \u266d).
    Raise ValueError for 'H4', 'C', 'C10', '' ..."""
    if not isinstance(name, str):
        raise ValueError("Note name must be text like 'A4', got %r." % (name,))
    text = name.strip().replace("\u266f", "#").replace("\u266d", "b")
    found = re.fullmatch(r"([A-G])([#b]?)([0-9])", text)
    if found is None:
        raise ValueError(
            "Bad note name %r. Use a letter A-G, an optional # or b, and "
            "one octave digit 0-9, for example 'A4', 'C#5' or 'Bb3'." % (name,))
    letter, accidental, octave = found.groups()
    shift = {"#": 1, "b": -1, "": 0}[accidental]
    midi = 12 * (int(octave) + 1) + LETTER_OFFSETS[letter] + shift
    if midi < 0 or midi > 127:
        raise ValueError("Note %r is outside the MIDI range 0..127." % (name,))
    return midi


def note_frequency(name):
    """'A4' -> 440.0, 'C4' -> 261.63, 'A5' -> 880.0 (Hz, 2 decimals).
    Uses midi_to_freq: f = 440 x 2^((m - 69) / 12)."""
    return round(midi_to_freq(note_to_midi(name)), 2)


def accidental_for(key):
    """'D major' -> 'sharp', 'F major' -> 'flat'. ValueError for an unknown key."""
    cleaned = _clean_key(key)
    if cleaned not in KEYS:
        raise ValueError("Unknown key: %r. Choose one of: %s." % (key, ", ".join(KEYS)))
    return KEYS[cleaned][2]


def note_name(midi, key="C major"):
    """61 -> 'C#4' in a sharp key, 'Db4' in a flat key. 60 -> 'C4' in every key.
    The octave number changes at C: B3 (59) is followed by C4 (60)."""
    _check_midi(midi)
    names = FLAT_NAMES if accidental_for(key) == "flat" else SHARP_NAMES
    # The 12 names repeat every octave, and middle C (60) starts octave 4
    return names[midi % 12] + str(midi // 12 - 1)


def octave_label(midi, key="C major"):
    """72 -> 'C in octave 5'. 70 in F major -> 'Bb in octave 4'."""
    name = note_name(midi, key)          # e.g. 'Bb4' or 'C5'
    return name[:-1] + " in octave " + name[-1]


def key_scale(key):
    """The 7 notes of the key as pitch classes.
    'C major' -> [0, 2, 4, 5, 7, 9, 11]; 'A minor' -> [9, 11, 0, 2, 4, 5, 7]."""
    cleaned = _clean_key(key)
    if cleaned not in KEYS:
        raise ValueError("Unknown key: %r. Choose one of: %s." % (key, ", ".join(KEYS)))
    tonic, mode, _ = KEYS[cleaned]
    steps = MAJOR_STEPS if mode == "major" else MINOR_STEPS
    return [(tonic + step) % 12 for step in steps]


def midi_to_freq(midi):
    """A4 (69) = 440 Hz. Diego's sound.py calls this."""
    # f = 440 x 2^((m - 69) / 12): every 12 steps up doubles the frequency
    return 440 * 2 ** ((midi - 69) / 12)


def _scale_steps(scale):
    # scale can be a name from SCALES (like "Pentatonic") or a list of steps
    if isinstance(scale, str):
        if scale in SCALES:
            return SCALES[scale]
        if _clean_key(scale) in KEYS:      # a key name such as "G major"
            return key_scale(scale)        # its notes only (F# in G major)
        raise ValueError("Unknown scale: " + scale)
    if len(scale) == 0:
        raise ValueError("A scale needs at least one step.")
    return list(scale)


def _ladder(scale):
    # Every melody note we can use, from lowest to highest
    steps = _scale_steps(scale)
    notes = []
    for octave in range(OCTAVES):
        for step in steps:
            notes.append(BASE_MIDI + 12 * octave + step)
    return sorted(notes)


def _check_cell(row, col, rows, cols):
    if row < 0 or row >= rows or col < 0 or col >= cols:
        raise ValueError("Cell (%s, %s) is outside the %sx%s board." % (row, col, rows, cols))


def _pan(col, cols):
    # Left edge of the board = 0, right edge = 1
    if cols == 1:
        return 0.5
    return col / (cols - 1)


def row_to_midi(row, rows, scale):
    """RULE: row of a birth -> pitch. Row 0 (top) = highest note.
    Raise ValueError if row is outside 0..rows-1."""
    if row < 0 or row > rows - 1:
        raise ValueError("Row %s is outside 0..%s." % (row, rows - 1))

    ladder = _ladder(scale)
    top = len(ladder) - 1
    if rows == 1:
        return ladder[top]      # only one row, so it is also the top row

    # Row 0 lands on the highest note, the last row on the lowest note,
    # and the rows in between are spread out evenly
    position = (rows - 1 - row) / (rows - 1)
    return ladder[round(position * top)]


def population_volume(living, total_cells):
    """RULE: more living cells -> louder. Return 0.3 .. 1.0."""
    if total_cells <= 0:
        raise ValueError("total_cells must be more than 0.")

    share = living / total_cells        # 0 = empty board, 1 = every cell alive
    share = max(0, min(1, share))       # keep it between 0 and 1
    return round(0.3 + 0.7 * share, 4)   # rounded so 50% gives a clean 0.65


def map_generation_to_notes(births, deaths, living, rows, cols, scale):
    """Apply all rules to one generation.
    births/deaths: lists of (row, col). Return list of Note
    (at most MAX_NOTES melody notes, plus an optional bass note)."""
    births = list(births)
    deaths = list(deaths)

    # Check every cell first so a bad one never gives half a result
    for row, col in births + deaths:
        _check_cell(row, col, rows, cols)

    volume = population_volume(living, rows * cols)
    notes = []

    # Melody: each birth plays one note. If more than MAX_NOTES cells are
    # born, only the first MAX_NOTES are played.
    for row, col in births[:MAX_NOTES]:
        pitch = row_to_midi(row, rows, scale)
        notes.append(Note(pitch, volume, _pan(col, cols), "melody"))

    # Bass: if anything died, add ONE bass note. Its pitch comes from the
    # average row of the deaths (same row rule as the melody), 2 octaves lower.
    if len(deaths) > 0:
        total_rows = 0
        for row, col in deaths:
            total_rows = total_rows + row
        average_row = round(total_rows / len(deaths))
        bass_pitch = row_to_midi(average_row, rows, scale) - BASS_DROP
        notes.append(Note(bass_pitch, volume, 0.5, "bass"))

    return notes


def all_midis(rows, scale):
    """Every MIDI note your rules can produce (so sounds can be pre-loaded)."""
    found = set()
    for row in range(rows):
        melody = row_to_midi(row, rows, scale)
        found.add(melody)
        found.add(melody - BASS_DROP)
    return sorted(found)


def describe_notes(notes, key="C major"):
    """Short text for the status bar, e.g. 'C4, E4, G5 + bass C2'."""
    melody_names = []
    bass_names = []
    for note in notes:
        if note.kind == "bass":
            bass_names.append(note_name(note.midi, key))
        else:
            melody_names.append(note_name(note.midi, key))

    parts = []
    if len(melody_names) > 0:
        parts.append(", ".join(melody_names))
    if len(bass_names) > 0:
        parts.append("bass " + ", ".join(bass_names))

    if len(parts) == 0:
        return "no notes"
    return " + ".join(parts)
