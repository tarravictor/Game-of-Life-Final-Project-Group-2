import unittest

import music

# standard table for octave 4 (Hz)
OCTAVE_4 = [
    ("C4", 261.63),
    ("D4", 293.66),
    ("E4", 329.63),
    ("F4", 349.23),
    ("G4", 392.00),
    ("A4", 440.00),
    ("B4", 493.88),
]


class TestFrequencies(unittest.TestCase):
    def test_a4_is_440(self):
        self.assertAlmostEqual(music.note_frequency("A4"), 440.0, delta=0.01)
        self.assertAlmostEqual(music.midi_to_freq(69), 440.0, delta=0.01)

    def test_c4_is_261_63(self):
        self.assertAlmostEqual(music.note_frequency("C4"), 261.63, delta=0.01)

    def test_every_natural_note_in_octave_4(self):
        for name, hz in OCTAVE_4:
            with self.subTest(note=name):
                self.assertAlmostEqual(music.note_frequency(name), hz, delta=0.01)

    def test_next_octave_doubles_the_frequency(self):
        self.assertAlmostEqual(music.note_frequency("A5"), 880.0, delta=0.01)
        self.assertAlmostEqual(music.note_frequency("A3"), 220.0, delta=0.01)


class TestNoteToMidi(unittest.TestCase):
    def test_natural_notes(self):
        self.assertEqual(music.note_to_midi("C4"), 60)
        self.assertEqual(music.note_to_midi("A4"), 69)
        self.assertEqual(music.note_to_midi("C5"), 72)
        self.assertEqual(music.note_to_midi("B3"), 59)

    def test_sharp_and_flat_name_give_same_note(self):
        self.assertEqual(music.note_to_midi("C#4"), 61)
        self.assertEqual(music.note_to_midi("Db4"), 61)
        self.assertEqual(music.note_to_midi("C#5"), 73)
        self.assertEqual(music.note_to_midi("Db5"), 73)
        self.assertEqual(music.note_to_midi("Bb3"), 58)

    def test_sharp_and_flat_signs(self):
        self.assertEqual(music.note_to_midi("C\u266f5"), 73)
        self.assertEqual(music.note_to_midi("B\u266d3"), 58)


class TestOctaves(unittest.TestCase):
    def test_c5_name_and_label(self):
        self.assertEqual(music.note_name(72), "C5")
        self.assertEqual(music.octave_label(72), "C in octave 5")

    def test_octave_number_goes_up_at_c_not_at_a(self):
        self.assertEqual(music.note_name(59), "B3")
        self.assertEqual(music.note_name(60), "C4")
        self.assertEqual(music.note_name(69), "A4")
        self.assertEqual(music.note_name(71), "B4")
        self.assertEqual(music.note_name(72), "C5")

    def test_octave_label_for_other_notes(self):
        self.assertEqual(music.octave_label(59), "B in octave 3")
        self.assertEqual(music.octave_label(70, "F major"), "Bb in octave 4")

    def test_middle_c_is_c4_in_every_key(self):
        for key in music.KEYS:
            with self.subTest(key=key):
                self.assertEqual(music.note_name(60, key), "C4")


class TestSharpsAndFlats(unittest.TestCase):
    def test_sharp_key_writes_sharp(self):
        self.assertEqual(music.note_name(61, "D major"), "C#4")
        self.assertEqual(music.note_name(66, "G major"), "F#4")
        self.assertEqual(music.note_name(68, "A major"), "G#4")
        self.assertEqual(music.note_name(66, "E minor"), "F#4")

    def test_flat_key_writes_flat(self):
        self.assertEqual(music.note_name(61, "F major"), "Db4")
        self.assertEqual(music.note_name(70, "F major"), "Bb4")
        self.assertEqual(music.note_name(70, "D minor"), "Bb4")

    def test_c_major_and_a_minor_use_sharps(self):
        self.assertEqual(music.note_name(61, "C major"), "C#4")
        self.assertEqual(music.note_name(61, "A minor"), "C#4")

    def test_accidental_for_each_key(self):
        self.assertEqual(music.accidental_for("D major"), "sharp")
        self.assertEqual(music.accidental_for("F major"), "flat")
        self.assertEqual(music.accidental_for("A minor"), "sharp")
        self.assertEqual(music.accidental_for("C major"), "sharp")
        self.assertEqual(music.accidental_for("B\u266d major"), "flat")

    def test_key_scales(self):
        self.assertEqual(music.key_scale("C major"), [0, 2, 4, 5, 7, 9, 11])
        self.assertEqual(music.key_scale("A minor"), [9, 11, 0, 2, 4, 5, 7])
        self.assertEqual(music.key_scale("G major"), [7, 9, 11, 0, 2, 4, 6])

    def test_at_least_8_keys_with_7_different_notes(self):
        self.assertGreaterEqual(len(music.KEYS), 8)
        for key in music.KEYS:
            with self.subTest(key=key):
                self.assertEqual(len(set(music.key_scale(key))), 7)


class TestMapGenerationWithKey(unittest.TestCase):
    def test_melody_stays_in_the_key_and_under_the_cap(self):
        births = []
        for i in range(8):
            births.append((i, i))
        notes = music.map_generation_to_notes(births, [], 8, 20, 20, "G major")
        melody = []
        bass = []
        for n in notes:
            if n.kind == "melody":
                melody.append(n)
            else:
                bass.append(n)
        g_major = [7, 9, 11, 0, 2, 4, 6]
        self.assertLessEqual(len(melody), 5)
        self.assertLessEqual(len(bass), 1)
        for n in melody:
            self.assertIn(n.midi % 12, g_major)

    def test_every_key_stays_in_key(self):
        births = []
        for r in range(5):
            births.append((r, r))
        for key in music.KEYS:
            allowed = music.key_scale(key)
            notes = music.map_generation_to_notes(births, [(1, 1)], 10, 8, 8, key)
            for n in notes:
                with self.subTest(key=key, midi=n.midi):
                    self.assertIn(n.midi % 12, allowed)

    def test_g_major_uses_f_sharp_not_f(self):
        births = []
        for r in range(5):
            births.append((r, 0))
        notes = music.map_generation_to_notes(births, [], 10, 5, 5, "G major")
        pitch_classes = []
        for n in notes:
            pitch_classes.append(n.midi % 12)
        self.assertIn(6, pitch_classes)
        self.assertNotIn(5, pitch_classes)

    def test_old_scale_names_still_work(self):
        births = [(0, 0), (3, 4), (7, 7)]
        notes = music.map_generation_to_notes(births, [(2, 2)], 20, 8, 8, "Pentatonic")
        self.assertGreater(len(notes), 0)


class TestBoundaryNotes(unittest.TestCase):
    def test_lowest_and_highest_midi_notes(self):
        self.assertEqual(music.note_to_midi("C0"), 12)
        self.assertEqual(music.note_to_midi("G9"), 127)

    def test_lowest_piano_note(self):
        self.assertEqual(music.note_to_midi("A0"), 21)
        self.assertAlmostEqual(music.note_frequency("A0"), 27.5, delta=0.01)

    def test_highest_piano_note(self):
        self.assertEqual(music.note_to_midi("C8"), 108)
        self.assertAlmostEqual(music.note_frequency("C8"), 4186.01, delta=0.01)


class TestInvalidNames(unittest.TestCase):
    def test_bad_note_names_raise_value_error(self):
        bad_names = ["H4", "C", "C10", "", "4", "a4", "C##4", "Cb", "A4x",
                     None, 69, "G#9", " ", "hello"]
        for bad in bad_names:
            with self.subTest(name=bad):
                with self.assertRaises(ValueError):
                    music.note_to_midi(bad)

    def test_note_frequency_rejects_bad_name(self):
        with self.assertRaises(ValueError):
            music.note_frequency("H4")

    def test_error_message_is_not_empty(self):
        try:
            music.note_to_midi("H4")
        except ValueError as err:
            self.assertTrue(len(str(err)) > 0)

    def test_unknown_key_name(self):
        with self.assertRaises(ValueError):
            music.note_name(61, "nope")
        with self.assertRaises(ValueError):
            music.accidental_for("H major")
        with self.assertRaises(ValueError):
            music.accidental_for("")

    def test_midi_must_be_a_whole_number(self):
        with self.assertRaises(ValueError):
            music.note_name(61.5)

    def test_map_generation_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            music.map_generation_to_notes([(0, 0)], [], 1, 5, 5, "Nonsense")
        with self.assertRaises(ValueError):
            # a birth outside the board
            music.map_generation_to_notes([(9, 9)], [], 1, 5, 5, "Major")


if __name__ == "__main__":
    unittest.main()
