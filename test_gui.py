"""Tests for gui.py helpers (no window needed).  Owner: Tarra"""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import gui
import patterns
from music import Note
from state import State


class TestGuiHelpers(unittest.TestCase):
    def test_click_inside_grid_gives_row_and_col(self):
        self.assertEqual(gui.cell_at((gui.GRID_X + gui.CELL + 1, gui.GRID_Y + 2 * gui.CELL + 1)), (2, 1))

    def test_click_outside_grid_is_ignored(self):
        self.assertIsNone(gui.cell_at((0, 0)))
        self.assertIsNone(gui.cell_at((gui.GRID_X + gui.GRID_W, gui.GRID_Y)))

    def test_pattern_is_centered_and_board_cleared(self):
        state = State(gui.ROWS, gui.COLS)
        state.toggle_cell(0, 0)
        gui.place_centered(state, patterns.BLOCK)
        self.assertEqual(state.count_living(), 4)
        self.assertEqual(state.grid[0][0], 0)
        self.assertEqual(state.grid[gui.ROWS // 2 - 1][gui.COLS // 2 - 1], 1)

    def test_faster_speed_means_more_steps(self):
        self.assertLess(gui.steps_per_second(1), gui.steps_per_second(10))

    def test_frequency_text_matches_the_note(self):
        self.assertEqual(gui.freq_text(69), "A4 = 440.00 Hz")
        self.assertEqual(gui.freq_text(60), "C4 = 261.63 Hz")

    def test_note_label_always_has_its_octave(self):
        self.assertEqual(gui.label_note(72), "C5")
        self.assertTrue(gui.label_note(61, "D major").endswith("4"))

    def test_row_labels_run_from_high_at_the_top_to_low_at_the_bottom(self):
        import music
        top = music.row_to_midi(0, gui.ROWS, gui.SCALE)
        self.assertEqual(gui.row_label(0), gui.label_note(top))
        self.assertGreater(top, music.row_to_midi(gui.ROWS - 1, gui.ROWS, gui.SCALE))

    def test_playing_cells_follow_music_rules(self):
        births = [(2, 1), (4, 2)] + [(9, c) for c in range(10)]
        rows, cols, bass_row = gui.playing_cells(births, [(1, 2), (3, 1)])
        self.assertEqual(len(rows | {9}), 3)            # only the first MAX_NOTES births play
        self.assertIn(1, cols)
        self.assertEqual(bass_row, 2)                   # average row of the deaths
        self.assertEqual(gui.playing_cells([], []), (set(), set(), None))

    def test_now_playing_chips_show_note_hz_and_column(self):
        notes = [Note(72, 0.5, 0.2, "melody"), Note(48, 0.5, 0.5, "bass")]
        chips = gui.playing_chips(notes, [(14, 19)])
        self.assertEqual(chips, [("C5 · 523.25 Hz · x20", "melody"), ("bass C3 · 130.81 Hz", "bass")])
        self.assertEqual(gui.playing_chips(None, []), [])

    def test_step_text_lists_melody_bass_and_hz(self):
        notes = [Note(72, 0.5, 0.2, "melody"), Note(69, 0.5, 0.4, "melody"), Note(48, 0.5, 0.5, "bass")]
        self.assertEqual(gui.describe_step(notes), "C5 A4 + bass C3   ·   C5 = 523.25 Hz")
        self.assertEqual(gui.describe_step(None), "-")


if __name__ == "__main__":
    unittest.main()
