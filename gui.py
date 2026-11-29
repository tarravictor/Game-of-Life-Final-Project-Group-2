"""gui.py - pygame window for Game of Life with Music.  Owner: Tarra

Layout follows the PR1 wireframe: the grid on the left, a side panel with
the controls on the right, and a status bar along the bottom.

The rules live in life.py and the controls' logic in state.py; this file only
draws and reads the mouse and keyboard.

Like a chessboard, the grid has labels on its edges: each row shows the note
it plays (y) and each column its number (x). When a note plays, its row and
column labels light up, so you can see which cell made which note.

PR3 (music focus): a Key button, note names with their octave and the key's
sharps or flats, the frequency of the last melody note, and Armas's on-screen
keyboard under the grid. Each of these switches on by itself as soon as the
teammate's part is in the folder (music.KEYS, note_name(midi, key),
keyboard.py, Diego's new instruments), so the app runs at every stage.

Run:  python gui.py
Keys: Space play/pause, S step, C clear, R random, M mute, K next key,
      1 block, 2 blinker, 3 glider, Up/Down speed
"""

import sys

import pygame

import music
import patterns
import sound
from state import State

try:                                    # Armas's keyboard.py (PR3)
    import keyboard as keyboard_view
    if not hasattr(keyboard_view, "draw_keyboard"):   # a different "keyboard" package
        keyboard_view = None
except ImportError:
    keyboard_view = None

# ---- sizes -------------------------------------------------------------
# With the keyboard the window gets a compact layout so it still fits a
# 1366 x 768 laptop screen; without it, the layout is the same as in PR2.
COMPACT = keyboard_view is not None
ROWS, COLS = 30, 40
CELL = 15 if COMPACT else 18
MARGIN = 16 if COMPACT else 20
TITLE_H = 48 if COMPACT else 56
STATUS_H = 60            # two lines: the board, then the music
KEYBOARD_H = 70 if COMPACT else 0
PANEL_W = 300
LABEL_W = 40             # left edge: the note each row plays (y)
LABEL_H = 18             # top edge: the column numbers (x)

# y positions inside the side panel (from the top of the grid)
LAYOUT = dict(sim=14, row1=40, row2=78, pat_label=122, pat=148, ik=192, inst=216, key=252,
              snd=294, vol=326, spd=352, mute=374, h=30) if COMPACT else \
         dict(sim=24, row1=56, row2=102, pat_label=158, pat=188, ik=252, inst=280, key=320,
              snd=372, vol=408, spd=440, mute=470, h=34)

GRID_X = MARGIN + LABEL_W
GRID_Y = TITLE_H + MARGIN + LABEL_H
GRID_W = COLS * CELL
GRID_H = ROWS * CELL
PANEL_X = GRID_X + GRID_W + MARGIN
WIDTH = PANEL_X + PANEL_W + MARGIN
KEYBOARD_Y = GRID_Y + GRID_H + MARGIN
STATUS_Y = KEYBOARD_Y + (KEYBOARD_H + MARGIN if KEYBOARD_H else 0)
HEIGHT = STATUS_Y + STATUS_H + MARGIN

# ---- colours (same palette as our PR slides) ---------------------------
PAPER = (242, 237, 228)
PANEL = (231, 224, 212)
LINE = (207, 198, 182)
INK = (28, 27, 25)
MUTED = (140, 135, 125)
ACCENT = (228, 87, 46)
WHITE = (255, 255, 255)
BIRTH = (228, 87, 46)
BASS = (59, 91, 219)
GLOW = (251, 222, 210)    # faint band across the grid for a playing row or column

PATTERNS = {"Block": patterns.BLOCK, "Blinker": patterns.BLINKER, "Glider": patterns.GLIDER}
INSTRUMENTS = list(sound.INSTRUMENTS)          # Piano, Organ, Bell (+ Diego's new ones)
SCALE = next(iter(music.SCALES))
KEYS = list(getattr(music, "KEYS", {}))         # Manalili's keys, e.g. "C major", "G major"


# ---- small helpers (no drawing, easy to test) --------------------------
def cell_at(pos):
    """Mouse position -> (row, col) on the grid, or None if outside it."""
    x, y = pos
    if not (GRID_X <= x < GRID_X + GRID_W and GRID_Y <= y < GRID_Y + GRID_H):
        return None
    return (y - GRID_Y) // CELL, (x - GRID_X) // CELL


def steps_per_second(speed):
    """Speed 1..10 -> generations per second (1 is slow, 10 is fast)."""
    return speed * 1.5


def place_centered(state, cells):
    """Clear the board and put a pattern in the middle."""
    state.clear()
    height = max(r for r, c in cells) + 1
    width = max(c for r, c in cells) + 1
    top = (ROWS - height) // 2
    left = (COLS - width) // 2
    for r, c in cells:
        state.grid[top + r][left + c] = 1


def notes_for(state, key=None):
    """Ask music.py for this generation's notes, in the chosen key when
    music.py has keys. If music.py fails, play nothing instead of crashing."""
    births, deaths = state.changes()
    try:
        notes = music.map_generation_to_notes(births, deaths, state.count_living(), ROWS, COLS, key or SCALE)
    except Exception:
        return None
    return notes if notes else None


def label_note(midi, key=None):
    """Note name with its octave, e.g. 'C5'. In a key, sharps or flats follow
    the key ('F#5' in G major, 'Bb4' in F major) once music.py supports it."""
    if key:
        try:
            return music.note_name(midi, key)
        except TypeError:               # PR2 note_name(midi) has no key yet
            pass
    return music.note_name(midi)


def freq_text(midi, key=None):
    """'A4 = 440.00 Hz': the note and the frequency it is played at."""
    return "%s = %.2f Hz" % (label_note(midi, key), music.midi_to_freq(midi))


def row_midi(row, key=None):
    """The note a birth in this row plays. Asks music.py the same way a real
    step does, so the label always matches what you hear."""
    try:
        notes = music.map_generation_to_notes([(row, 0)], [], 0, ROWS, COLS, key or SCALE)
        return notes[0].midi
    except Exception:
        return music.row_to_midi(row, ROWS, SCALE)


def row_label(row, key=None):
    """The note a row plays, e.g. 'C5' (row 0 at the top is the highest)."""
    return label_note(row_midi(row, key), key)


def playing_cells(births, deaths):
    """Which rows and columns made this step's notes, using music.py's rules:
    the first MAX_NOTES births play the melody, and the average row of the
    deaths plays the bass. Returns (melody_rows, melody_cols, bass_row)."""
    played = list(births)[:music.MAX_NOTES]
    rows = {r for r, c in played}
    cols = {c for r, c in played}
    deaths = list(deaths)
    bass_row = round(sum(r for r, c in deaths) / len(deaths)) if deaths else None
    return rows, cols, bass_row


def playing_chips(notes, births, key=None):
    """One chip per note for the lower screen: what played, its Hz, and the
    column (x) of the cell that made it. Melody notes come from the births in
    order (music.py's rule), the bass from the average row of the deaths."""
    chips = []
    cols = [c for r, c in list(births)[:music.MAX_NOTES]]
    melody = [n for n in (notes or []) if n.kind == "melody"]
    for i, n in enumerate(melody):
        where = " · x%d" % (cols[i] + 1) if i < len(cols) else ""
        chips.append(("%s · %.2f Hz%s" % (label_note(n.midi, key), music.midi_to_freq(n.midi), where), "melody"))
    for n in (notes or []):
        if n.kind == "bass":
            chips.append(("bass %s · %.2f Hz" % (label_note(n.midi, key), music.midi_to_freq(n.midi)), "bass"))
    return chips


def describe_step(notes, key=None):
    """Status-bar text for one step: melody notes, the bass note, and the
    frequency of the first melody note."""
    if not notes:
        return "-"
    melody = [n for n in notes if n.kind == "melody"]
    bass = [n for n in notes if n.kind == "bass"]
    text = " ".join(label_note(n.midi, key) for n in melody)
    if bass:
        text += (" + " if text else "") + "bass " + label_note(bass[0].midi, key)
    first = (melody or bass)[0]
    return text + "   ·   " + freq_text(first.midi, key)


# ---- widgets ------------------------------------------------------------
class Button:
    def __init__(self, label, rect, action):
        self.label = label
        self.rect = pygame.Rect(rect)
        self.action = action

    def draw(self, screen, font, active=False, hover=False):
        fill = INK if active else (WHITE if not hover else (250, 247, 241))
        pygame.draw.rect(screen, fill, self.rect, border_radius=6)
        pygame.draw.rect(screen, INK, self.rect, 1, border_radius=6)
        text = font.render(self.label, True, PAPER if active else INK)
        screen.blit(text, text.get_rect(center=self.rect.center))


class Slider:
    def __init__(self, label, rect, low, high, value):
        self.label = label
        self.rect = pygame.Rect(rect)
        self.low, self.high, self.value = low, high, value
        self.dragging = False

    def knob_x(self):
        span = self.high - self.low
        return self.rect.x + (self.value - self.low) * self.rect.w // span

    def set_from_x(self, x):
        span = self.high - self.low
        ratio = min(max((x - self.rect.x) / self.rect.w, 0), 1)
        self.value = self.low + round(ratio * span)

    def draw(self, screen, font):
        screen.blit(font.render(self.label, True, INK), (self.rect.x - 92, self.rect.y - 9))
        pygame.draw.line(screen, INK, (self.rect.x, self.rect.centery), (self.rect.right, self.rect.centery), 3)
        knob = pygame.Rect(0, 0, 14, 22)
        knob.center = (self.knob_x(), self.rect.centery)
        pygame.draw.rect(screen, ACCENT, knob, border_radius=3)
        value = font.render(str(self.value), True, MUTED)
        screen.blit(value, (self.rect.right + 18, self.rect.y - 9))


# ---- the app ------------------------------------------------------------
class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Game of Life with Music")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 16)
        self.small = pygame.font.SysFont("arial", 14)
        self.bold = pygame.font.SysFont("arial", 17, bold=True)
        self.title = pygame.font.SysFont("arial", 22, bold=True)
        self.tiny = pygame.font.SysFont("arial", 11 if COMPACT else 12)

        self.state = State(ROWS, COLS)
        self.engine = sound.SoundEngine()
        self.instrument = 0
        self.key_index = 0
        self.lit = {}                       # {midi: "melody" or "bass"} for the keyboard
        self.playing = (set(), set(), None)  # rows, columns and bass row that just played
        self.chips = []                      # "Now playing" chips for the lower screen
        self.last_births, self.last_deaths = [], []
        self.last_notes = "-"
        self.timer = 0.0
        self.running = True

        place_centered(self.state, patterns.GLIDER)
        self.build_controls()

    def build_controls(self):
        x = PANEL_X + 16
        w2 = (PANEL_W - 16 * 2 - 10) // 2
        w3 = (PANEL_W - 16 * 2 - 20) // 3
        L, h = LAYOUT, LAYOUT["h"] + 2
        self.buttons = [
            Button("Play / Pause", (x, GRID_Y + L["row1"], w2, h), self.state.toggle_play),
            Button("Step", (x + w2 + 10, GRID_Y + L["row1"], w2, h), self.step),
            Button("Clear", (x, GRID_Y + L["row2"], w2, h), self.clear),
            Button("Random", (x + w2 + 10, GRID_Y + L["row2"], w2, h), self.state.randomize),
        ]
        y = GRID_Y + L["pat"]
        for i, name in enumerate(PATTERNS):
            self.buttons.append(Button(name, (x + i * (w3 + 10), y, w3, h),
                                       lambda n=name: place_centered(self.state, PATTERNS[n])))
        self.instrument_button = Button("", (x, GRID_Y + L["inst"], PANEL_W - 32, L["h"]), self.next_instrument)
        self.key_button = Button("", (x, GRID_Y + L["key"], PANEL_W - 32, L["h"]), self.next_key)
        self.buttons += [self.instrument_button, self.key_button]
        self.mute_button = Button("Mute", (x, GRID_Y + L["mute"], w2, h), self.engine.toggle_mute)
        self.buttons.append(self.mute_button)
        self.volume = Slider("Volume", (x + 92, GRID_Y + L["vol"], 150, 12), 0, 10, self.engine.volume)
        self.speed = Slider("Speed", (x + 92, GRID_Y + L["spd"], 150, 12), 1, 10, self.state.speed)
        self.sliders = [self.volume, self.speed]

    # actions
    def step(self):
        self.state.step_once()
        self.last_births, self.last_deaths = self.state.changes()
        notes = notes_for(self.state, self.key())
        if notes:
            self.engine.play(notes, INSTRUMENTS[self.instrument])
            self.lit = {n.midi: n.kind for n in notes}
            self.playing = playing_cells(self.last_births, self.last_deaths)
        else:
            self.lit = {}
            self.playing = (set(), set(), None)
        self.chips = playing_chips(notes, self.last_births, self.key())
        self.last_notes = describe_step(notes, self.key())

    def clear(self):
        self.state.clear()
        self.engine.stop_all()
        self.last_births, self.last_deaths = [], []
        self.last_notes = "-"
        self.lit = {}
        self.playing = (set(), set(), None)
        self.chips = []

    def next_instrument(self):
        self.instrument = (self.instrument + 1) % len(INSTRUMENTS)

    def key(self):
        """The chosen key, or None until music.py has KEYS."""
        return KEYS[self.key_index] if KEYS else None

    def next_key(self):
        if KEYS:
            self.key_index = (self.key_index + 1) % len(KEYS)

    # input
    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            cell = cell_at(event.pos)
            if cell is not None:
                self.state.toggle_cell(*cell)
                return
            for slider in self.sliders:
                if slider.rect.inflate(20, 24).collidepoint(event.pos):
                    slider.dragging = True
                    self.move_slider(slider, event.pos[0])
                    return
            for button in self.buttons:
                if button.rect.collidepoint(event.pos):
                    button.action()
                    return
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            for slider in self.sliders:
                slider.dragging = False
        elif event.type == pygame.MOUSEMOTION:
            for slider in self.sliders:
                if slider.dragging:
                    self.move_slider(slider, event.pos[0])
        elif event.type == pygame.KEYDOWN:
            keys = {
                pygame.K_SPACE: self.state.toggle_play, pygame.K_s: self.step,
                pygame.K_c: self.clear, pygame.K_r: self.state.randomize,
                pygame.K_m: self.engine.toggle_mute, pygame.K_k: self.next_key,
                pygame.K_1: lambda: place_centered(self.state, patterns.BLOCK),
                pygame.K_2: lambda: place_centered(self.state, patterns.BLINKER),
                pygame.K_3: lambda: place_centered(self.state, patterns.GLIDER),
                pygame.K_UP: lambda: self.state.set_speed(self.state.speed + 1),
                pygame.K_DOWN: lambda: self.state.set_speed(self.state.speed - 1),
            }
            if event.key in keys:
                keys[event.key]()
            self.speed.value = self.state.speed

    def move_slider(self, slider, x):
        slider.set_from_x(x)
        if slider is self.volume:
            self.engine.set_volume(slider.value)
        else:
            self.state.set_speed(slider.value)

    def update(self, seconds):
        if not self.state.playing:
            self.timer = 0.0
            return
        self.timer += seconds
        if self.timer >= 1 / steps_per_second(self.state.speed):
            self.timer = 0.0
            self.step()

    # drawing
    def draw(self):
        s = self.screen
        s.fill(PAPER)
        pygame.draw.rect(s, INK, (0, 0, WIDTH, TITLE_H))
        title = self.title.render("Game of Life with Music", True, PAPER)
        s.blit(title, title.get_rect(midleft=(MARGIN, TITLE_H // 2)))
        sub = self.small.render("BTIS2 Group 2 · click cells to make them alive or dead", True, LINE)
        s.blit(sub, sub.get_rect(midright=(WIDTH - MARGIN, TITLE_H // 2)))
        self.draw_grid()
        self.draw_panel()
        self.draw_keyboard()
        self.draw_status()
        pygame.display.flip()

    def draw_grid(self):
        s = self.screen
        pygame.draw.rect(s, WHITE, (GRID_X, GRID_Y, GRID_W, GRID_H))
        rows, cols, bass_row = self.playing
        for r in rows:          # faint bands lead from the labels to the cells that played
            pygame.draw.rect(s, GLOW, (GRID_X, GRID_Y + r * CELL, GRID_W, CELL))
        for c in cols:
            pygame.draw.rect(s, GLOW, (GRID_X + c * CELL, GRID_Y, CELL, GRID_H))
        self.draw_axes()
        born = set(self.last_births)
        for r in range(ROWS):
            for c in range(COLS):
                if self.state.grid[r][c] == 1:
                    colour = BIRTH if (r, c) in born else INK
                    pygame.draw.rect(s, colour, (GRID_X + c * CELL + 1, GRID_Y + r * CELL + 1, CELL - 1, CELL - 1))
        for c in range(COLS + 1):
            x = GRID_X + c * CELL
            pygame.draw.line(s, LINE, (x, GRID_Y), (x, GRID_Y + GRID_H))
        for r in range(ROWS + 1):
            y = GRID_Y + r * CELL
            pygame.draw.line(s, LINE, (GRID_X, y), (GRID_X + GRID_W, y))
        pygame.draw.rect(s, INK, (GRID_X, GRID_Y, GRID_W + 1, GRID_H + 1), 2)

    def draw_axes(self):
        """Chessboard-style labels: column numbers on top (x), each row's note on the left (y).
        The labels of the notes that just played are highlighted."""
        s = self.screen
        rows, cols, bass_row = self.playing
        key = self.key()
        font = self.tiny
        for c in range(COLS):
            box = pygame.Rect(GRID_X + c * CELL, GRID_Y - LABEL_H, CELL, LABEL_H - 2)
            on = c in cols
            if on:
                pygame.draw.rect(s, BIRTH, box, border_radius=3)
            text = font.render(str(c + 1), True, WHITE if on else MUTED)
            s.blit(text, text.get_rect(center=box.center))
        for r in range(ROWS):
            box = pygame.Rect(GRID_X - LABEL_W, GRID_Y + r * CELL, LABEL_W - 4, CELL)
            name = row_label(r, key)
            colour = None
            if r in rows:
                colour = BIRTH
            elif r == bass_row:
                colour = BASS
                bass = [m for m, kind in self.lit.items() if kind == "bass"]
                if bass:
                    name = label_note(bass[0], key)       # the bass sounds 2 octaves lower
            if colour:
                pygame.draw.rect(s, colour, box.inflate(0, -2), border_radius=3)
            if r == bass_row and r in rows:     # the bass comes from a row that also played melody
                pygame.draw.circle(s, BASS, (box.x + 5, box.centery), 4)
            text = font.render(name, True, WHITE if colour else MUTED)
            s.blit(text, text.get_rect(midright=(box.right - 4, box.centery)))

    def draw_panel(self):
        s = self.screen
        panel = pygame.Rect(PANEL_X, GRID_Y, PANEL_W, GRID_H + 1)
        pygame.draw.rect(s, PANEL, panel, border_radius=8)
        pygame.draw.rect(s, LINE, panel, 1, border_radius=8)
        x = PANEL_X + 16
        w2 = (PANEL_W - 16 * 2 - 10) // 2
        L = LAYOUT
        for label, y in [("SIMULATION", L["sim"]), ("PATTERNS", L["pat_label"]), ("INSTRUMENT & KEY", L["ik"]), ("SOUND & SPEED", L["snd"])]:
            s.blit(self.bold.render(label, True, ACCENT), (x, GRID_Y + y))
        self.instrument_button.label = INSTRUMENTS[self.instrument] + "  ▸  next"
        self.key_button.label = ("Key: " + self.key() + "  ▸  next") if KEYS else "Key: waiting for music.py"
        self.mute_button.label = "Unmute" if self.engine.muted else "Mute"
        mouse = pygame.mouse.get_pos()
        for button in self.buttons:
            active = (button.label == "Play / Pause" and self.state.playing) or \
                     (button is self.mute_button and self.engine.muted)
            button.draw(s, self.font, active, button.rect.collidepoint(mouse))
        for slider in self.sliders:
            slider.draw(s, self.font)
        s.blit(self.small.render(self.engine.status(), True, MUTED), (x + w2 + 22, GRID_Y + L["mute"] + 10))
        hint = "Space play · S step · R random · K key"
        s.blit(self.small.render(hint, True, MUTED), (x, GRID_Y + GRID_H - 24))

    def draw_keyboard(self):
        """Armas's keyboard.py, lit with this step's notes (only if it is in the folder)."""
        if not keyboard_view:
            return
        width = WIDTH - 2 * MARGIN
        if not hasattr(self, "key_rects"):
            self.key_rects = keyboard_view.key_rects(MARGIN, KEYBOARD_Y, width, KEYBOARD_H)
        try:
            keyboard_view.draw_keyboard(self.screen, self.key_rects, self.lit, self.small, self.key() or "C major")
        except Exception as error:      # never let a drawing bug stop the music
            self.screen.blit(self.small.render("keyboard.py: " + str(error), True, ACCENT), (MARGIN, KEYBOARD_Y))

    def draw_status(self):
        s = self.screen
        y = STATUS_Y
        bar = pygame.Rect(MARGIN, y, WIDTH - 2 * MARGIN, STATUS_H)
        pygame.draw.rect(s, PANEL, bar, border_radius=8)
        pygame.draw.rect(s, LINE, bar, 1, border_radius=8)
        state = "Playing" if self.state.playing else ("Stopped: " + self.state.stop_reason if self.state.stopped else "Paused")
        board = [
            "Generation: %d" % self.state.generation,
            "Living cells: %d" % self.state.count_living(),
            "Births: %d" % len(self.last_births),
            "Deaths: %d" % len(self.last_deaths),
            state,
        ]
        top = self.font.render("   |   ".join(board), True, INK)
        s.blit(top, top.get_rect(midleft=(MARGIN + 16, y + 18)))
        # second line: "Now playing", one chip per note, changing with every step
        cy = y + 42
        x = MARGIN + 16
        label = self.small.render("Now playing:", True, INK)
        s.blit(label, label.get_rect(midleft=(x, cy)))
        x += label.get_width() + 10
        right = INSTRUMENTS[self.instrument] + ("  ·  " + self.key() if self.key() else "")
        right_text = self.small.render(right, True, MUTED)
        limit = bar.right - 16 - right_text.get_width() - 10
        if not self.chips:
            s.blit(self.small.render("nothing (no cells were born or died)", True, MUTED), (x, cy - 8))
        for text, kind in self.chips:
            img = self.tiny.render(text, True, WHITE)
            chip = pygame.Rect(x, cy - 10, img.get_width() + 12, 20)
            if chip.right > limit:
                s.blit(self.small.render("…", True, MUTED), (x, cy - 9))
                break
            pygame.draw.rect(s, BIRTH if kind == "melody" else BASS, chip, border_radius=10)
            s.blit(img, img.get_rect(center=chip.center))
            x = chip.right + 5
        s.blit(right_text, right_text.get_rect(midright=(bar.right - 16, cy)))

    def run(self):
        while self.running:
            seconds = self.clock.tick(60) / 1000
            for event in pygame.event.get():
                self.handle(event)
            self.update(seconds)
            self.draw()
        pygame.quit()


def main():
    App().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
