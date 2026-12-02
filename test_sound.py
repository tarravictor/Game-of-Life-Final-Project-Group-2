"""test_sound.py - Tests for sound.py (runs without an audio device)."""
import music
from music import Note
import sound
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

MIDIS = [69, 60, 73]   # A4, C4, C#5


def fake_freq(midi):
    return 440 * 2 ** ((midi - 69) / 12)


class TestSoundEngine(unittest.TestCase):
    def setUp(self):
        patcher = patch("music.midi_to_freq", side_effect=fake_freq)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.engine = sound.SoundEngine()

    def test_play_returns_number_of_notes(self):
        notes = [Note(60, 1.0, 0.5, "melody"), Note(36, 0.8, 0.5, "bass")]
        self.assertEqual(self.engine.play(notes, "Piano"), 2)

    def test_unknown_instrument(self):
        with self.assertRaises(ValueError):
            self.engine.play([Note(60, 1.0, 0.5, "melody")], "Kazoo")

    def test_muted_plays_nothing(self):
        self.engine.toggle_mute()
        self.assertEqual(self.engine.status(), "Sound: muted")
        self.assertEqual(self.engine.play(
            [Note(60, 1.0, 0.5, "melody")], "Bell"), 0)

    def test_volume_is_clamped(self):
        self.engine.set_volume(99)
        self.assertEqual(self.engine.volume, 10)
        self.engine.set_volume(-3)
        self.assertEqual(self.engine.volume, 0)

    def test_no_audio_device(self):
        self.engine.available = False
        self.assertEqual(self.engine.status(), "Sound: unavailable")
        self.assertEqual(self.engine.play(
            [Note(60, 1.0, 0.5, "melody")], "Organ"), 0)


class TestInstruments(unittest.TestCase):
    def test_six_instruments(self):
        names = list(sound.INSTRUMENTS)
        self.assertEqual(len(names), 6)
        for name in ["Saxophone", "Guitar", "Flute"]:
            self.assertIn(name, names)

    def test_every_instrument_plays_a_note(self):
        engine = sound.SoundEngine()
        for name in sound.INSTRUMENTS:
            with patch("music.midi_to_freq", side_effect=fake_freq):
                started = engine.play([Note(60, 1.0, 0.5, "melody")], name)
            # 0 only if there is no audio device
            self.assertIn(started, [0, 1])

    def test_instruments_sound_different(self):
        names = list(sound.INSTRUMENTS)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a = sound.INSTRUMENTS[names[i]](261.63)
                b = sound.INSTRUMENTS[names[j]](261.63)
                same_length = len(a) == len(b)
                if same_length:
                    self.assertFalse(abs(a - b).max() < 0.01)

    def test_length_is_between_half_and_one_and_a_half_seconds(self):
        for name in sound.INSTRUMENTS:
            wave = sound.INSTRUMENTS[name](440)
            seconds = len(wave) / sound.SAMPLE_RATE
            self.assertTrue(0.5 <= seconds <= 1.5)

    def test_measured_frequency_matches_the_note(self):
        for name in sound.INSTRUMENTS:
            for midi in MIDIS:
                expected = fake_freq(midi)
                measured = sound.measure_frequency(
                    sound.INSTRUMENTS[name](expected))
                self.assertLessEqual(abs(measured - expected) / expected, 0.01)

class TestInstrumentFrequencyPerInstrument(unittest.TestCase):
    def check_instrument(self, name):
        for note in ["A4", "C4", "C#5"]:
            expected = music.note_frequency(note)
            wave = sound.INSTRUMENTS[name](expected)
            measured = sound.measure_frequency(wave)
            with self.subTest(instrument=name, note=note):
                self.assertAlmostEqual(measured / expected, 1.0, delta=0.01)

    def test_piano(self):
        self.check_instrument("Piano")

    def test_organ(self):
        self.check_instrument("Organ")

    def test_bell(self):
        self.check_instrument("Bell")

    def test_saxophone(self):
        self.check_instrument("Saxophone")

    def test_guitar(self):
        self.check_instrument("Guitar")

    def test_flute(self):
        self.check_instrument("Flute")
if __name__ == "__main__":
    unittest.main()
