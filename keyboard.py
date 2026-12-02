"""keyboard.py - Draw an on-screen piano for the Game of Life music visualizer.

This module only draws the keyboard. It does not generate notes or play audio.

Public functions:
    key_rects(x, y, width, height)
        Return {midi_number: pygame.Rect} for every key from C2 through C6.

    draw_keyboard(surface, x, y, width, height, active_notes=None,
                  key="C major", font=None)
        Draw the keyboard and return the same MIDI-to-rectangle dictionary.

active_notes may contain music.Note objects or plain MIDI integers.
Melody notes are highlighted orange; bass notes are highlighted blue.
"""

import pygame
import music


FIRST_MIDI = 36   # C2
LAST_MIDI = 84    # C6
WHITE_PITCHES = (0, 2, 4, 5, 7, 9, 11)
BLACK_PITCHES = (1, 3, 6, 8, 10)

WHITE_COLOR = (248, 248, 242)
BLACK_COLOR = (35, 35, 42)
BORDER_COLOR = (65, 65, 70)
MELODY_COLOR = (245, 145, 45)  # orange
BASS_COLOR = (65, 145, 230)    # blue
LABEL_COLOR = (45, 45, 45)


def key_rects(x, y, width, height):
    """Return a dictionary mapping MIDI note numbers to pygame.Rect objects.

    The keyboard covers C2 to C6. Black keys are narrower and overlap the
    upper part of the white keys, as on a real piano.
    """
    white_midis = [
        midi for midi in range(FIRST_MIDI, LAST_MIDI + 1)
        if midi % 12 in WHITE_PITCHES
    ]

    white_width = width / len(white_midis)
    black_width = white_width * 0.62
    black_height = height * 0.62

    rectangles = {}
    white_positions = {}

    for index, midi in enumerate(white_midis):
        left = round(x + index * white_width)
        right = round(x + (index + 1) * white_width)
        rect = pygame.Rect(left, y, max(1, right - left), height)
        rectangles[midi] = rect
        white_positions[midi] = index

    # Add black keys after white keys. Their rectangles sit over the white keys.
    for midi in range(FIRST_MIDI, LAST_MIDI + 1):
        if midi % 12 not in BLACK_PITCHES:
            continue

        previous_white = midi - 1
        if previous_white not in white_positions:
            continue

        boundary = x + (white_positions[previous_white] + 1) * white_width
        left = round(boundary - black_width / 2)
        rect = pygame.Rect(
            left, y, max(1, round(black_width)), max(1, round(black_height))
        )
        rectangles[midi] = rect

    return rectangles


def _active_note_kinds(active_notes):
    """Convert Note objects or MIDI integers into {midi: kind}."""
    active = {}
    if active_notes is None:
        return active

    for item in active_notes:
        if isinstance(item, int):
            active[item] = "melody"
        else:
            midi = getattr(item, "midi", None)
            kind = getattr(item, "kind", "melody")
            if isinstance(midi, int):
                # If the same pitch appears as both kinds, bass gets priority.
                if midi not in active or kind == "bass":
                    active[midi] = kind

    return active


def draw_keyboard(
    surface, x, y, width, height, active_notes=None, key="C major", font=None
):
    """Draw C2-C6 on the supplied Pygame surface and return key rectangles.

    Pass the current generation's Note objects as active_notes. The selected
    musical key is passed to music.note_name so labels use sharps or flats
    appropriate to that key.
    """
    rectangles = key_rects(x, y, width, height)
    active = _active_note_kinds(active_notes)

    if font is None:
        font_size = max(12, min(18, int(height * 0.16)))
        font = pygame.font.SysFont(None, font_size)

    # Draw white keys first so black keys can be drawn over them.
    for midi in range(FIRST_MIDI, LAST_MIDI + 1):
        if midi % 12 not in WHITE_PITCHES:
            continue
        rect = rectangles[midi]
        color = WHITE_COLOR
        if midi in active:
            color = BASS_COLOR if active[midi] == "bass" else MELODY_COLOR
        pygame.draw.rect(surface, color, rect)
        pygame.draw.rect(surface, BORDER_COLOR, rect, 1)

        # Label every C with its octave number: C2, C3, C4, C5, and C6.
        if midi % 12 == 0:
            label = font.render(music.note_name(midi, key), True, LABEL_COLOR)
            label_rect = label.get_rect(
                center=(rect.centerx, rect.bottom - max(10, int(height * 0.12)))
            )
            surface.blit(label, label_rect)

    # Draw black keys last so they appear on top of the white keys.
    for midi in range(FIRST_MIDI, LAST_MIDI + 1):
        if midi % 12 not in BLACK_PITCHES:
            continue
        rect = rectangles[midi]
        color = BLACK_COLOR
        if midi in active:
            color = BASS_COLOR if active[midi] == "bass" else MELODY_COLOR
        pygame.draw.rect(surface, color, rect, border_radius=2)
        pygame.draw.rect(surface, BORDER_COLOR, rect, 1, border_radius=2)

    return rectangles


if __name__ == "__main__":
    # Small standalone preview for testing this module before GUI integration.
    pygame.init()
    window_width, window_height = 1100, 260
    screen = pygame.display.set_mode((window_width, window_height))
    pygame.display.set_caption("Keyboard Preview - C2 to C6")
    clock = pygame.time.Clock()
    running = True

    # Example highlighted notes: orange melody and blue bass.
    demo_notes = [
        music.Note(60, 0.8, 0.5, "melody"),
        music.Note(64, 0.8, 0.5, "melody"),
        music.Note(48, 0.8, 0.5, "bass"),
    ]

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((225, 228, 233))
        draw_keyboard(
            screen, 25, 45, window_width - 50, 190,
            active_notes=demo_notes, key="C major"
        )
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()
