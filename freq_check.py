"""freq_check.py - Frequency check for every instrument.  Owner: Diego
Builds A4, C4 and C#5 on each instrument, measures the Hz with numpy.fft
and compares it with the expected Hz from music.py (must be within 1%).

Run:  python freq_check.py"""

import music
import sound

NOTES = [("A4", 69), ("C4", 60), ("C#5", 73)]
TOLERANCE = 0.01


def check_all():
    """Return a list of (instrument, note, expected, measured, ok) rows."""
    rows = []
    for name in sound.INSTRUMENTS:
        for note_text, midi in NOTES:
            expected = music.midi_to_freq(midi)
            wave = sound.INSTRUMENTS[name](expected)
            measured = sound.measure_frequency(wave)
            ok = abs(measured - expected) / expected <= TOLERANCE
            rows.append((name, note_text, expected, measured, ok))
    return rows


if __name__ == "__main__":
    print("%-10s %-5s %10s %10s %7s %s" %
          ("Instrument", "Note", "Expected", "Measured", "Error", "OK?"))
    for name, note_text, expected, measured, ok in check_all():
        error = abs(measured - expected) / expected * 100
        if ok:
            result = "OK"
        else:
            result = "FAIL"
        print("%-10s %-5s %8.2f Hz %7.2f Hz %6.2f%% %s" %
              (name, note_text, expected, measured, error, result))
