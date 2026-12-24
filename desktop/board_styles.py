#!/usr/bin/env python3
"""
board_styles.py - the looks of Matmatov and the screen that chooses between them.

Every theme can be played in 3D or in 2D, with the same pieces. "Classic" is
the original flat set and exists in 2D only.
"""
import json
import os

import pygame

from board3d import Board3D

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, "set3d")
SETTINGS_FILE = os.path.join(HERE, "display_settings.json")
# key: (name, light square, dark square, border)
THEMES = {
    "teal": ("Royal Teal", (196, 164, 122), (43, 98, 101), (64, 42, 32)),
    "wood": ("Classic Wood", (230, 204, 164), (138, 94, 64), (70, 42, 26)),
    "crimson": ("Crimson Court", (214, 196, 172), (72, 62, 63), (34, 28, 30)),
    "neon": ("Neon Night", (86, 90, 122), (38, 39, 60), (112, 82, 235)),
    "classic": ("Classic", (240, 217, 181), (161, 119, 90), (46, 32, 24)),
}
# Height of each piece in 2D, as a part of the square.
SIZE_2D = {"P": .80, "N": .91, "B": .93, "R": .87, "Q": .97, "K": 1.0}


class BoardStyle:
    """The current theme and view, remembered between sessions."""

    def __init__(self, classic_images):
        self.classic = classic_images
        self.boards = {}
        self.flat = {}
        self.theme, self.view = "teal", "3D"
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                data = json.load(f)
            if data.get("theme") in THEMES:
                self.theme = data["theme"]
            if data.get("board") in ("2D", "3D"):
                self.view = data["board"]
        except (OSError, ValueError, AttributeError):
            pass
        self.set(save=False)

    @staticmethod
    def installed():
        return [t for t in THEMES if t == "classic"
                or os.path.isfile(os.path.join(FOLDER, t, "atlas.png"))]

    def choices(self):
        return [t for t in self.installed() if self.view == "2D" or t != "classic"]

    def set(self, theme=None, view=None, save=True):
        theme, view = theme or self.theme, view or self.view
        if theme == "classic" and view == "3D":
            theme = "teal"
        if theme != "classic" and not self._board(theme).ok:
            theme, view = "classic", "2D"           # picture files are missing
        self.theme, self.view = theme, view
        if save:
            try:
                with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                    json.dump({"board": view, "theme": theme}, f)
            except OSError:
                pass

    def next_theme(self):
        c = self.choices()
        self.set(theme=c[(c.index(self.theme) + 1) % len(c)])

    def _board(self, theme):
        if theme not in self.boards:
            self.boards[theme] = Board3D(os.path.join(FOLDER, theme))
        return self.boards[theme]

    @property
    def board3d(self):
        return self._board(self.theme) if self.view == "3D" else None

    @property
    def colors(self):
        return THEMES[self.theme][1:]

    @property
    def label(self):
        return f"{THEMES[self.theme][0]}, {self.view}"

    def pieces(self, size):
        """Pieces for the flat board."""
        if self.theme == "classic":
            return self.classic
        if (self.theme, size) not in self.flat:
            out = {}
            for (letter, white), icon in self._board(self.theme).icons.items():
                h = int(size * SIZE_2D[letter])
                small = pygame.transform.smoothscale(icon, (h, h))
                s = pygame.Surface((size, size), pygame.SRCALPHA)
                s.blit(small, ((size - h) // 2, (size - h) * 2 // 3))
                out[(letter, white)] = s
            self.flat[(self.theme, size)] = out
        return self.flat[(self.theme, size)]

    def icons(self, size, classic):
        """Pieces of equal height for the side panel and the promotion box."""
        if self.theme == "classic":
            return classic
        return {k: pygame.transform.smoothscale(v, (size, size))
                for k, v in self._board(self.theme).icons.items()}


class StyleMenu:
    """The Board & Theme screen."""

    def __init__(self, gui, width, button_class):
        self.gui, self.cx, self.Button = gui, width // 2, button_class
        self.thumbs = {}

    def _thumb(self, theme, view):
        key = (theme, view)
        if key not in self.thumbs:
            try:
                self.thumbs[key] = pygame.image.load(
                    os.path.join(FOLDER, "thumbs", f"{theme}_{view.lower()}.png")).convert()
            except (OSError, pygame.error):
                self.thumbs[key] = None
        return self.thumbs[key]

    def _cards(self):
        items = self.gui.style.choices()
        w, h, gap = 264, 222, 20
        cols = 2 if len(items) <= 4 else 3
        for i, theme in enumerate(items):
            row = i // cols
            n = min(cols, len(items) - row * cols)
            x = self.cx - (n * w + (n - 1) * gap) // 2 + (i % cols) * (w + gap)
            yield theme, pygame.Rect(x, 158 + row * (h + gap), w, h)

    def _views(self):
        return [("3D", self.Button((self.cx - 168, 92, 160, 44), "3D board", None)),
                ("2D", self.Button((self.cx + 8, 92, 160, 44), "2D board", None))]

    def _back(self):
        return self.Button((self.cx - 100, 662, 200, 46), "Back", None)

    def draw(self, colors):
        g, (bg, gold, fg, card) = self.gui, colors
        style = g.style
        g.screen.fill(bg)
        title = g.menu_title_font.render("Board & Theme", True, gold)
        g.screen.blit(title, title.get_rect(center=(self.cx, 48)))
        for view, b in self._views():
            g.draw_button(b, g.menu_font)
            if view == style.view:
                pygame.draw.rect(g.screen, gold, b.rect, width=3, border_radius=10)
        mouse = pygame.mouse.get_pos()
        for theme, r in self._cards():
            pygame.draw.rect(g.screen, card, r, border_radius=12)
            pic = self._thumb(theme, style.view)
            if pic:
                g.screen.blit(pic, pic.get_rect(midtop=(r.centerx, r.y + 8)))
            chosen = theme == style.theme
            name = g.menu_font.render(THEMES[theme][0], True, gold if chosen else fg)
            g.screen.blit(name, name.get_rect(center=(r.centerx, r.bottom - 18)))
            if chosen or r.collidepoint(mouse):
                pygame.draw.rect(g.screen, gold, r, width=3 if chosen else 1, border_radius=12)
        g.draw_button(self._back(), g.menu_font)

    def press(self, pos):
        """Returns True when Back was clicked."""
        for view, b in self._views():
            if b.rect.collidepoint(pos):
                self.gui.set_style(view=view)
                return False
        for theme, r in self._cards():
            if r.collidepoint(pos):
                self.gui.set_style(theme=theme)
                return False
        return self._back().rect.collidepoint(pos)
