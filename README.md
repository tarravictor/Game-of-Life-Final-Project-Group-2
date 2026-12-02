# Game of Life with Music: Final Project, Group 2

Conway's Game of Life where every birth plays a note. Cells are born and die by the B3/S23 rule, and the births are turned into notes that are played on a generated instrument. There are 6 instruments: Piano, Organ, Bell, Saxophone, Guitar and Flute. All sounds are built from math (NumPy), so there are no recorded songs.

## What the prototype does

The GUI (`gui.py`) shows the grid, a side panel with the controls, and a status bar. Press play and every birth plays a note; deaths play a bass note. The Instrument button cycles through all 6 instruments. The text prototype (`main.py`) prints each generation as `#` (alive) and `.` (dead). If there is no audio device, the app keeps running and the sound status is "Sound: unavailable".

## Instruments

| Instrument | How it is built | Sound |
|---|---|---|
| Piano | 4 harmonics, instant start, fast fade | Struck, then fades |
| Organ | 3 harmonics, steady | Steady and full |
| Bell | 4 uneven partials, slow fade | Metallic ring |
| Saxophone | 6 strong harmonics, soft start, steady | Reedy and rich |
| Guitar | 6 harmonics, instant start, high harmonics fade first | Plucked string |
| Flute | almost a pure tone, slow start, steady | Airy and soft |

Every instrument plays the note's real frequency. `freq_check.py` builds A4, C4 and C#5 on each instrument, measures the Hz with `numpy.fft` and checks it is within 1% of the expected Hz.

## Requirements

- Python 3.10 or newer (tested on Python 3.14.7)
- pygame-ce 2.5+ (window, input, audio playback; provides the `pygame` module)
- numpy 2.5+ (building the tones and measuring frequency with `numpy.fft`)
- unittest (built in to Python, used for tests)

## Install

```
pip install -r requirements.txt
```

## Run

The GUI (pygame window):

```
python gui.py
```

Keys: Space play/pause, S step, C clear, R random, M mute, K next key (12 keys; note names use sharps or flats to match the key), 1 block, 2 blinker, 3 glider, Up/Down speed. Click a cell to make it alive or dead. Click the Instrument button to switch instrument.

The text prototype:

```
python main.py
```

Optional: choose the pattern, board size and number of generations.

```
python main.py glider 8 8 12
```

The arguments are: pattern (`block`, `blinker` or `glider`), rows, columns, maximum generations.

## Run the tests

All unit tests:

```
python -m unittest
```

The frequency check (prints expected Hz, measured Hz and OK for every instrument):

```
python freq_check.py
```

## Who wrote which file

| File | Owner | Job |
|---|---|---|
| `life.py` | Armas | Core algorithm: grid, neighbour count, B3/S23 rule, next generation, births and deaths, stopping (empty / stable / limit) |
| `patterns.py` | Armas | Block, Blinker and Glider, and `place_pattern` |
| `keyboard.py` | Armas | On-screen piano (C2 to C6) under the grid; the keys that play light up (orange melody, blue bass) |
| `state.py` | Tumulac | Play/pause, step, clear, random, speed and cell toggling (no drawing) |
| `test_life.py` | Tumulac | Unit tests: 3 normal, 1 boundary, 1 invalid-input, plus state tests |
| `music.py` | Manalili | Rules that turn births and deaths into notes (`Note`, `midi_to_freq`); note names with octaves, 12 keys, sharps and flats by key (`note_name`, `note_frequency`, `KEYS`) |
| `test_music.py` | Tumulac | Tests for `music.py`: frequencies A to G, octaves, sharps and flats, invalid note names |
| `sound.py` | Diego | Builds the 6 instrument tones, measures frequency (`measure_frequency`) and plays the notes (`SoundEngine`) |
| `test_sound.py` | Diego, Tumulac | Tests for `sound.py`, including the frequency check for each instrument |
| `freq_check.py` | Diego | Frequency check: measured Hz vs expected Hz for every instrument |
| `gui.py` | Tarra | pygame window: grid with note (y) and column (x) labels that light up, side panel, keyboard, “Now playing” bar (uses `state.py`, `music.py`, `sound.py`, `keyboard.py`) |
| `test_gui.py` | Tarra | Tests for the GUI helpers |
| `main.py` | Tarra | Text prototype: reads input, prints generations, joins the modules |
| `requirements.txt` | Diego | Libraries to install (pygame, numpy) |

## Members

- Victor Danielle Tarra
- Joaquin Carmelo Armas
- Ethan Austin Manalili
- Ethan Jarren Diego
- Rain Andrei Tumulac