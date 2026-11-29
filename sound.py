"""sound.py - Generated instrument tones and playback.  Owner: Diego
NumPy builds the waves; pygame.mixer plays them. No recorded songs."""

import numpy as np
import pygame
import music   # from Manalili

SAMPLE_RATE = 44100


def make_time(seconds):
    return np.linspace(0, seconds, int(SAMPLE_RATE * seconds), endpoint=False)


def normalize(wave):
    return wave / np.max(np.abs(wave))


def harmonics(freq, t, amps):
    """Stack sine waves: the 1st at freq, the 2nd at 2 x freq, and so on."""
    wave = np.zeros(len(t))
    for i in range(len(amps)):
        wave = wave + amps[i] * np.sin(2 * np.pi * freq * (i + 1) * t)
    return wave


def piano(freq):
    """Return a NumPy array of samples (about 0.5-1.5 s long)."""
    t = make_time(1.0)
    wave = np.zeros(len(t))
    for k in range(1, 5):
        wave = wave + np.sin(2 * np.pi * freq * k * t) / k
    attack = np.minimum(t / 0.005, 1.0)
    wave = wave * attack * np.exp(-4 * t)
    return normalize(wave)


def organ(freq):
    t = make_time(0.8)
    wave = harmonics(freq, t, [1.0, 0.5, 0.25])
    attack = np.minimum(t / 0.03, 1.0)
    release = np.minimum((0.8 - t) / 0.08, 1.0)
    return normalize(wave * attack * release)


def bell(freq):
    t = make_time(1.5)
    wave = np.zeros(len(t))
    ratios = [1.0, 2.76, 5.4, 8.93]
    amps = [1.0, 0.6, 0.4, 0.25]
    for i in range(len(ratios)):
        wave = wave + amps[i] * np.sin(2 * np.pi * freq * ratios[i] * t)
    attack = np.minimum(t / 0.002, 1.0)
    return normalize(wave * attack * np.exp(-3 * t))


def saxophone(freq):
    """Reedy: many strong harmonics, a soft start, a steady held note."""
    t = make_time(1.0)
    wave = harmonics(freq, t, [1.0, 0.8, 0.65, 0.45, 0.35, 0.2])
    attack = np.minimum(t / 0.05, 1.0)
    release = np.minimum((1.0 - t) / 0.1, 1.0)
    wobble = 1 + 0.08 * np.sin(2 * np.pi * 5 * t)
    return normalize(wave * attack * release * wobble)


def guitar(freq):
    """Plucked: instant start, and the higher harmonics fade fastest."""
    t = make_time(1.2)
    wave = np.zeros(len(t))
    amps = [1.0, 0.7, 0.5, 0.35, 0.2, 0.1]
    for i in range(len(amps)):
        fade = np.exp(-(3 + 2 * i) * t)
        wave = wave + amps[i] * fade * np.sin(2 * np.pi * freq * (i + 1) * t)
    attack = np.minimum(t / 0.002, 1.0)
    return normalize(wave * attack)


def flute(freq):
    """Airy and soft: almost a pure tone, with a slow start."""
    t = make_time(0.9)
    wave = harmonics(freq, t, [1.0, 0.25, 0.08])
    attack = np.minimum(t / 0.08, 1.0)
    release = np.minimum((0.9 - t) / 0.1, 1.0)
    return normalize(wave * attack * release)


INSTRUMENTS = {
    "Piano": piano,
    "Organ": organ,
    "Bell": bell,
    "Saxophone": saxophone,
    "Guitar": guitar,
    "Flute": flute,
}


def measure_frequency(wave):
    """Find the loudest frequency (in Hz) in a wave, using numpy.fft."""
    window = np.hanning(len(wave))
    size = len(wave) * 8
    spectrum = np.abs(np.fft.rfft(wave * window, size))
    peak = int(np.argmax(spectrum))
    return peak * SAMPLE_RATE / size


class SoundEngine:
    def __init__(self, enabled=True):
        """If pygame.mixer is not available, set self.available = False
        and keep working silently."""
        self.available = True
        self.muted = not enabled
        self.volume = 7
        self.sounds = {}
        try:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2)
            pygame.mixer.set_num_channels(32)
        except (pygame.error, NotImplementedError):
            self.available = False

    def status(self):
        """'Sound: on', 'Sound: muted' or 'Sound: unavailable'
        (shown in the status bar)."""
        if not self.available:
            return "Sound: unavailable"
        if self.muted:
            return "Sound: muted"
        return "Sound: on"

    def build(self, instrument, midi):
        key = (instrument, midi)
        if key not in self.sounds:
            wave = INSTRUMENTS[instrument](music.midi_to_freq(midi))
            mono = (wave * 0.5 * 32767).astype(np.int16)
            stereo = np.column_stack((mono, mono))
            self.sounds[key] = pygame.mixer.Sound(buffer=stereo.tobytes())
        return self.sounds[key]

    def preload(self, midis):
        """Build a pygame Sound for every instrument x midi in advance."""
        if not self.available:
            return
        for name in INSTRUMENTS:
            for midi in midis:
                self.build(name, midi)

    def set_volume(self, level):
        """Whole number 0..10. Clamp out-of-range values."""
        level = int(level)
        if level < 0:
            level = 0
        if level > 10:
            level = 10
        self.volume = level

    def toggle_mute(self):
        self.muted = not self.muted

    def play(self, notes, instrument):
        """Play a list of Note on the named instrument. Return how many started.
        Raise ValueError for an unknown instrument."""
        if instrument not in INSTRUMENTS:
            raise ValueError("Unknown instrument: " + str(instrument))
        if not self.available or self.muted:
            return 0
        started = 0
        for note in notes:
            sound = self.build(instrument, note.midi)
            sound.set_volume(self.volume / 10 * note.volume)
            channel = sound.play()
            if channel is not None:
                left = min(1.0, 2 * (1 - note.pan))
                right = min(1.0, 2 * note.pan)
                channel.set_volume(left, right)
                started = started + 1
        return started

    def stop_all(self):
        """Stop every sound (used by Clear and Reset)."""
        if self.available:
            pygame.mixer.stop()
