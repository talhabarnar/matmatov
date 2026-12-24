#!/usr/bin/env python3
"""
board3d.py - the 3D board and pieces of Matmatov.

The set was modelled for this game and rendered once, from a fixed camera, for
every piece on every square (files in set3d/). Drawing is only picture copying,
so it needs no 3D library and no graphics card.
"""
import json
import os

import chess
import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
LAST = (255, 196, 70, 105)
PICKED = (96, 236, 200, 130)
CHECK = (235, 48, 40, 165)
TARGET = (255, 214, 120, 215)
LABEL = (214, 178, 116)
LETTER = {chess.PAWN: "P", chess.KNIGHT: "N", chess.BISHOP: "B",
          chess.ROOK: "R", chess.QUEEN: "Q", chess.KING: "K"}


class Board3D:
    def __init__(self, folder=os.path.join(HERE, "set3d")):
        self.ok = False
        self.flip = False          # True: Black sits at the front
        try:
            with open(os.path.join(folder, "set3d.json"), encoding="utf-8") as f:
                data = json.load(f)
            atlas = pygame.image.load(os.path.join(folder, "atlas.png")).convert_alpha()
            self.plate = pygame.image.load(os.path.join(folder, "board.png")).convert()
        except (OSError, ValueError, pygame.error):
            return
        self.corners, self.base = data["corners"], data["base"]
        self.files, self.ranks = data["files"], data["ranks"]
        # "wK47" = white king, file 4, rank 7; "sK47" = its shadow
        self.sprites = {k: (atlas.subsurface(r[:4]), (r[4], r[5])) for k, r in data["sprites"].items()}
        self.masks = {}
        self.marks = {}
        self.icons = {}
        for k, r in data["icons"].items():
            self.icons[(k[1], k[0] == "w")] = atlas.subsurface(r)
        self.font = pygame.font.SysFont(None, 20)
        self.ok = True

    # -- geometry: v = (file, rank) as seen from the front of the board
    def _view(self, square):
        f, r = chess.square_file(square), chess.square_rank(square)
        return (7 - f, 7 - r) if self.flip else (f, r)

    def center(self, square):
        f, r = self._view(square)
        return self.base[r][f]

    def _point(self, v, u, w):
        """Point (u, w), each 0..1, inside a square."""
        f, r = v
        (ax, ay), (bx, by) = self.corners[r][f], self.corners[r][f + 1]
        (dx, dy), (cx, cy) = self.corners[r + 1][f], self.corners[r + 1][f + 1]
        lx, ly, hx, hy = ax + (bx - ax) * u, ay + (by - ay) * u, dx + (cx - dx) * u, dy + (cy - dy) * u
        return lx + (hx - lx) * w, ly + (hy - ly) * w

    def ground(self, pos):
        """The square under a point, ignoring the pieces."""
        x, y = pos
        for square in chess.SQUARES:
            v = self._view(square)
            q = [self._point(v, *p) for p in ((0, 0), (1, 0), (1, 1), (0, 1))]
            if all((q[(i + 1) % 4][0] - q[i][0]) * (y - q[i][1])
                   - (q[(i + 1) % 4][1] - q[i][1]) * (x - q[i][0]) <= 0 for i in range(4)):
                return square
        return None

    def pick(self, pos, board, selected=None, targets=(), usable=None):
        """The square a click means. Tall pieces cover the squares behind them."""
        ground, over = self.ground(pos), []
        for square, piece in board.piece_map().items():
            key = self._key(piece, square)
            surf, (x, y) = self.sprites[key]
            px, py = int(pos[0] - x), int(pos[1] - y)
            if 0 <= px < surf.get_width() and 0 <= py < surf.get_height():
                if key not in self.masks:
                    self.masks[key] = pygame.mask.from_surface(surf, 90)
                if self.masks[key].get_at((px, py)):
                    over.append(square)
        over.sort(key=lambda s: self._view(s)[1])        # nearest first
        if selected is not None:                          # a legal target wins
            for s in [ground] + over:
                if s is not None and s in targets:
                    return s
        if usable:                                        # nearest piece that can move
            for s in over + [ground]:
                if s in usable:
                    return s
        return over[0] if over else ground

    def _key(self, piece, square):
        f, r = self._view(square)
        return f"{'w' if piece.color else 'b'}{LETTER[piece.piece_type]}{f}{r}"

    # -- drawing
    def _mark(self, v, kind, color):
        """A tinted square, dot or frame lying flat on the board (cached)."""
        key = (v, kind, color)
        if key not in self.marks:
            import math
            pts = [self._point(v, *p) for p in ((0, 0), (1, 0), (1, 1), (0, 1))]
            x0, y0 = int(min(p[0] for p in pts)) - 1, int(min(p[1] for p in pts)) - 1
            w, h = int(max(p[0] for p in pts)) + 2 - x0, int(max(p[1] for p in pts)) + 2 - y0
            k = 4
            big = pygame.Surface((w * k, h * k), pygame.SRCALPHA)
            big.fill((*color[:3], 0))

            def shape(points, c):
                q = [self._point(v, *p) for p in points]
                pygame.draw.polygon(big, c, [((a - x0) * k, (b - y0) * k) for a, b in q])

            def sq(m):
                return ((m, m), (1 - m, m), (1 - m, 1 - m), (m, 1 - m))
            if kind == "fill":
                shape(sq(.015), color)
            elif kind == "dot":
                shape([(.5 + .15 * math.cos(a / 24 * math.pi), .5 + .15 * math.sin(a / 24 * math.pi))
                       for a in range(48)], color)
            else:
                shape(sq(.02), color)
                shape(sq(.11), (*color[:3], 0))
            self.marks[key] = (pygame.transform.smoothscale(big, (w, h)), (x0, y0))
        return self.marks[key]

    def draw(self, screen, board, last_move=None, selected=None, targets=()):
        screen.blit(self.plate, (0, 0))
        for i in range(8):
            f, r = (7 - i, 7 - i) if self.flip else (i, i)
            for text, p in (("abcdefgh"[f], self.files[i]), (str(r + 1), self.ranks[i])):
                s = self.font.render(text, True, LABEL)
                screen.blit(s, s.get_rect(center=p))
        marks = []
        if last_move:
            marks += [(last_move.from_square, "fill", LAST), (last_move.to_square, "fill", LAST)]
        if board.is_check():
            marks.append((board.king(board.turn), "fill", CHECK))
        if selected is not None:
            marks.append((selected, "fill", PICKED))
        for t in set(targets):
            marks.append((t, "frame" if board.piece_at(t) else "dot", TARGET))
        for square, kind, color in marks:
            screen.blit(*self._mark(self._view(square), kind, color))
        pieces = sorted(((self._view(s), self._key(p, s)) for s, p in board.piece_map().items()),
                        key=lambda t: (-t[0][1], abs(t[0][0] - 3.5) * -1))
        for _, key in pieces:
            screen.blit(*self.sprites["s" + key[1:]])
        for _, key in pieces:
            screen.blit(*self.sprites[key])
