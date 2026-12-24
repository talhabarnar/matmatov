#!/usr/bin/env python3
"""
Visual (GUI) chess app - play vs Stockfish (10 skill tiers) or two players,
plus a "Learn: Famous Games" trainer that auto-plays verified historical
checkmates move by move, with pause/resume and a jump to the final mating
sequence.

A persistent "level" system tracks progress across sessions; reaching
level 100 unlocks HARDCORE AI (full-strength engine, deep search).

Quick/legacy usage (skips the menu, starts directly):
    python3 chess_gui.py --no-menu --level 10
    python3 chess_gui.py --no-menu --pvp

Controls (playing):
    Click to move / click to pick a menu option.
    Pawn reaching the last rank opens a promotion picker.
    R key: new game (same settings).
    M key: back to main menu.
    B key: switch between the 3D and the 2D board.    T key: next theme.
    ESC or closing the window: quit.

Controls (Learn mode):
    Space: play / pause the auto-playback.
    Left / Right arrows: step back / forward one move.
    Home / End: jump to the start / end of the game.
    M key: back to the game list.
"""
import argparse
import json
import os
import sys
import shutil
import threading
import queue

try:
    import pygame
except ImportError:
    print("pygame is not installed. Run first:\n  pip3 install pygame")
    sys.exit(1)

try:
    import chess
except ImportError:
    print("python-chess is not installed. Run first:\n  pip3 install python-chess")
    sys.exit(1)
import chess.engine

try:
    from famous_games import FAMOUS_GAMES
except ImportError:
    FAMOUS_GAMES = []

from board_styles import BoardStyle, StyleMenu
from coach import Coach, CoachMenu

BOARD_SIZE = 640
SQ = BOARD_SIZE // 8
STATUS_H = 46
COORD_MARGIN = 24
SIDE_PANEL_W = 260
WIN_W = COORD_MARGIN + BOARD_SIZE + SIDE_PANEL_W
WIN_H = COORD_MARGIN + BOARD_SIZE + COORD_MARGIN + STATUS_H

BG = (24, 22, 20)
SELECT_COLOR = (130, 151, 105)
MOVE_DOT = (35, 35, 35, 160)
LAST_MOVE_COLOR = (205, 199, 110)
CHECK_COLOR = (206, 72, 63)
STATUS_BG = (18, 17, 16)
STATUS_FG = (235, 235, 230)
PANEL_BG = (33, 30, 27)
PANEL_FG = (225, 222, 215)
PANEL_HEAD = (190, 160, 110)
COORD_FG = (190, 185, 175)
OVERLAY_BG = (0, 0, 0, 170)
BTN_BG = (58, 52, 45)
BTN_BG_HOVER = (80, 72, 60)
BTN_BG_LOCKED = (40, 36, 32)
BTN_FG = (235, 232, 225)
BTN_FG_LOCKED = (120, 115, 108)
BTN_SUB_FG = (190, 185, 175)
BTN_BORDER = (110, 95, 70)
GOLD = (205, 165, 90)

PIECE_VALUE = {"p": 1, "n": 3, "b": 3, "r": 5, "q": 9, "k": 0}
PIECE_FILE = {
    ("P", True): "wP", ("N", True): "wN", ("B", True): "wB",
    ("R", True): "wR", ("Q", True): "wQ", ("K", True): "wK",
    ("P", False): "bP", ("N", False): "bN", ("B", False): "bB",
    ("R", False): "bR", ("Q", False): "bQ", ("K", False): "bK",
}
UNICODE_FOR_PANEL = {
    "P": "\u2659", "N": "\u2658", "B": "\u2657", "R": "\u2656", "Q": "\u2655", "K": "\u2654",
    "p": "\u265F", "n": "\u265E", "b": "\u265D", "r": "\u265C", "q": "\u265B", "k": "\u265A",
}

# ---- Leveling / progression system ----
HARDCORE_UNLOCK_LEVEL = 100
WIN_PTS = 3
DRAW_PTS = 2
LOSS_PTS = 1
STATS_FILENAME = "player_stats.json"

# ---- 10 difficulty tiers ----
# (display name, Stockfish "Skill Level" 0-20, search depth ~= "moves ahead")
TIERS = [
    ("1. Beginner",      0,  2),
    ("2. Novice",        2,  4),
    ("3. Apprentice",    4,  6),
    ("4. Intermediate",  6,  8),
    ("5. Advanced",      8, 11),
    ("6. Skilled",      10, 14),
    ("7. Expert",       13, 17),
    ("8. Master",       16, 20),
    ("9. Grandmaster",  18, 25),
    ("10. Epic",        20, 30),
]
HARDCORE_SKILL = 20
HARDCORE_DEPTH = 40

# ---- Learn / Trainer mode ----
LEARN_HIGHLIGHT_LAST = 10   # how many final plies count as "the mating sequence"
LEARN_SPEED_MS = 1100       # default autoplay interval between moves


def find_stockfish():
    here = os.path.dirname(os.path.abspath(__file__))
    local = os.path.join(here, "stockfish")
    if os.path.isfile(local) and os.access(local, os.X_OK):
        return local
    return shutil.which("stockfish")


def load_piece_images(folder, size):
    images = {}
    ok = os.path.isdir(folder)
    if ok:
        for key, fname in PIECE_FILE.items():
            path = os.path.join(folder, f"{fname}.png")
            if os.path.isfile(path):
                img = pygame.image.load(path).convert_alpha()
                img = pygame.transform.smoothscale(img, (size, size))
                images[key] = img
            else:
                ok = False
    return images, ok and len(images) == 12


def stats_path():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, STATS_FILENAME)


def load_stats():
    default = {"level": 0, "games": 0, "wins": 0, "draws": 0, "losses": 0}
    p = stats_path()
    if os.path.isfile(p):
        try:
            with open(p, "r") as f:
                data = json.load(f)
            for k in default:
                data.setdefault(k, default[k])
            return data
        except Exception:
            return default
    return default


def save_stats(stats):
    try:
        with open(stats_path(), "w") as f:
            json.dump(stats, f, indent=2)
    except Exception:
        pass


class Button:
    def __init__(self, rect, label, action, locked=False, sublabel=""):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.locked = locked
        self.sublabel = sublabel


class ChessGUI:
    def __init__(self, direct_vs_computer=None, direct_level=5):
        pygame.init()
        pygame.display.set_caption("Matmatov")
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.clock = pygame.time.Clock()

        here = os.path.dirname(os.path.abspath(__file__))
        self.piece_images, self.images_ok = load_piece_images(
            os.path.join(here, "pieces"), int(SQ * 0.82)
        )
        self.promo_images, _ = load_piece_images(
            os.path.join(here, "pieces"), int(SQ * 0.62)
        )
        self.classic_promo_images = self.promo_images
        self.style = BoardStyle(self.piece_images)
        self.style_menu = StyleMenu(self, WIN_W, Button)
        self.set_style(save=False)
        self.font = pygame.font.SysFont(None, int(SQ * 0.6))
        self.status_font = pygame.font.SysFont(None, 22)
        self.coord_font = pygame.font.SysFont(None, 18)
        self.panel_font = pygame.font.SysFont(None, 20)
        self.panel_head_font = pygame.font.SysFont(None, 24, bold=True)
        self.overlay_font = pygame.font.SysFont(None, 46, bold=True)
        self.overlay_sub_font = pygame.font.SysFont(None, 22)
        self.menu_title_font = pygame.font.SysFont(None, 38, bold=True)
        self.menu_font = pygame.font.SysFont(None, 22)
        self.menu_sub_font = pygame.font.SysFont(None, 16)
        self.menu_small_font = pygame.font.SysFont(None, 20)
        self.ctrl_font = pygame.font.SysFont(None, 18)

        self.stats = load_stats()

        self.board = chess.Board()
        self.selected_square = None
        self.legal_targets = []
        self.last_move = None
        self.vs_computer = True
        self.human_color = chess.WHITE
        self.engine = None
        self.tier_name = "5. Advanced"
        self.skill = 8
        self.depth = 11
        self.hardcore = False
        self.engine_thinking = False
        self.engine_result_q = queue.Queue()
        self.status_message = ""
        self.move_history = []
        self.captured_white = []
        self.captured_black = []
        self.pending_promotion = None
        self.xp_awarded = True
        self.last_award_text = ""
        self.buttons = []

        # ---- Learn / Trainer mode state ----
        self.learn_games = sorted(
            FAMOUS_GAMES, key=lambda g: (g["difficulty"], len(g["moves"]))
        )
        self.learn_game = None
        self.learn_moves_san = []
        self.learn_board = chess.Board()
        self.learn_ply = 0
        self.learn_last_move = None
        self.learn_playing_auto = False
        self.learn_accum_ms = 0
        self.learn_speed_ms = LEARN_SPEED_MS
        self.learn_buttons = []

        self.coach = Coach(find_stockfish())
        self.coach_menu = CoachMenu(self, WIN_W)

        if direct_vs_computer is None:
            self.state = "menu_main"
        else:
            self.vs_computer = direct_vs_computer
            self.skill = max(0, min(20, direct_level))
            self.depth = 16
            self.tier_name = f"Level {direct_level}"
            self.state = "playing"
            self._start_engine()
            self.coach.new_game(self.board, self.vs_computer, self.human_color)

    # ---------- board style ----------
    def set_style(self, theme=None, view=None, save=True):
        self.style.set(theme, view, save)
        self.board3d = self.style.board3d
        self.use_3d = self.board3d is not None
        self.piece_images = self.style.pieces(int(SQ * 0.96))
        self.panel_images = self.style.icons(64, self.style.classic)
        self.promo_images = self.style.icons(int(SQ * 0.86), self.classic_promo_images)

    def board_flipped(self):
        """Your own pieces stand at the front when you play Black."""
        return self.state == "playing" and self.vs_computer and self.human_color == chess.BLACK

    # ---------- engine ----------
    def _start_engine(self):
        if self.engine:
            try:
                self.engine.quit()
            except Exception:
                pass
            self.engine = None
        if not self.vs_computer:
            self.status_message = "Two-player mode"
            return
        sf_path = find_stockfish()
        if not sf_path:
            self.status_message = "Stockfish not found - using random moves"
            return
        try:
            self.engine = chess.engine.SimpleEngine.popen_uci(sf_path)
            if self.hardcore:
                self.engine.configure({"Skill Level": HARDCORE_SKILL})
                self.status_message = "HARDCORE AI - full strength, no mercy"
            else:
                self.engine.configure({"Skill Level": self.skill})
                self.status_message = f"Playing vs {self.tier_name}"
        except Exception as e:
            self.engine = None
            self.status_message = f"Stockfish failed to start: {e}"

    def engine_limit(self):
        if self.hardcore:
            return chess.engine.Limit(depth=HARDCORE_DEPTH, time=8.0)
        return chess.engine.Limit(depth=self.depth, time=5.0)

    # ---------- coordinate helpers ----------
    def board_origin(self):
        return COORD_MARGIN, COORD_MARGIN

    def square_from_pixel(self, x, y):
        if self.use_3d:
            movable = {m.from_square for m in self.board.legal_moves} - {self.selected_square}
            return self.board3d.pick((x, y), self.board, self.selected_square, self.legal_targets, movable)
        ox, oy = self.board_origin()
        bx, by = x - ox, y - oy
        if bx < 0 or by < 0 or bx >= BOARD_SIZE or by >= BOARD_SIZE:
            return None
        file = bx // SQ
        rank = 7 - (by // SQ)
        if self.board_flipped():
            file, rank = 7 - file, 7 - rank
        return chess.square(file, rank)

    def pixel_from_square(self, square):
        if self.use_3d:
            cx, cy = self.board3d.center(square)
            return int(cx) - SQ // 2, int(cy) - SQ // 2
        ox, oy = self.board_origin()
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        if self.board_flipped():
            file, rank = 7 - file, 7 - rank
        return ox + file * SQ, oy + (7 - rank) * SQ

    # ---------- main menu ----------
    def build_main_menu(self):
        self.buttons = []
        cx = WIN_W // 2
        w, h = 300, 72
        self.buttons.append(
            Button((cx - w - 20, 260, w, h), "Play Chess", ("goto_play", None))
        )
        self.buttons.append(
            Button((cx + 20, 260, w, h), "Learn: Famous Games", ("goto_learn", None))
        )
        self.buttons.append(
            Button((cx - 150, 490, 300, 54), "Coach Settings", ("goto_coach", None))
        )
        self.buttons.append(
            Button((cx - 150, 556, 300, 54), f"Board: {self.style.label}", ("goto_style", None))
        )

    def draw_menu_main(self):
        self.screen.fill(BG)
        title = self.menu_title_font.render("Matmatov", True, GOLD)
        rect = title.get_rect(center=(WIN_W // 2, 150))
        self.screen.blit(title, rect)
        sub = self.menu_font.render(
            "Play Stockfish across 10 tiers, or learn from famous checkmates.", True, PANEL_FG
        )
        rect2 = sub.get_rect(center=(WIN_W // 2, 195))
        self.screen.blit(sub, rect2)
        for btn in self.buttons:
            self.draw_button(btn, self.menu_font)
        self.draw_level_banner(y=400)

    # ---------- menus (play) ----------
    def build_side_menu(self):
        self.buttons = []
        cx = WIN_W // 2
        w, h = 220, 60
        self.buttons.append(Button((cx - w - 20, 260, w, h), "Play White", ("side", chess.WHITE)))
        self.buttons.append(Button((cx + 20, 260, w, h), "Play Black", ("side", chess.BLACK)))
        self.buttons.append(Button((cx - 100, 440, 200, 46), "Back", ("back_main", None)))

    def build_mode_menu(self):
        self.buttons = []
        col_w, row_h, row_gap, col_gap = 260, 46, 10, 40
        grid_w = col_w * 2 + col_gap
        left_x = WIN_W // 2 - grid_w // 2
        col_x = [left_x, left_x + col_w + col_gap]
        start_y = 190
        for i, (name, skill, depth) in enumerate(TIERS):
            col = i // 5
            row = i % 5
            x = col_x[col]
            y = start_y + row * (row_h + row_gap)
            sub = f"sees ~{depth} moves ahead"
            self.buttons.append(
                Button((x, y, col_w, row_h), name, ("tier", (name, skill, depth)), sublabel=sub)
            )
        bottom_y = start_y + 5 * (row_h + row_gap) + 10
        locked = self.stats["level"] < HARDCORE_UNLOCK_LEVEL
        label = "HARDCORE AI" + ("  \U0001F512" if locked else "  \u2605")
        self.buttons.append(
            Button((left_x, bottom_y, grid_w, 50), label, ("hardcore", None), locked=locked,
                   sublabel=f"sees ~{HARDCORE_DEPTH} moves ahead, no limits")
        )
        bottom_y += 60
        self.buttons.append(Button((left_x, bottom_y, grid_w, 46), "Two Players (PVP)", ("pvp", None)))

    def build_locked_menu(self):
        self.buttons = []
        cx = WIN_W // 2
        w, h = 200, 52
        self.buttons.append(Button((cx - w // 2, 420, w, h), "Back", ("back", None)))

    def draw_button(self, btn, font, sub_font=None):
        mouse = pygame.mouse.get_pos()
        hovered = btn.rect.collidepoint(mouse) and not btn.locked
        if btn.locked:
            bg, fg = BTN_BG_LOCKED, BTN_FG_LOCKED
        else:
            bg, fg = (BTN_BG_HOVER if hovered else BTN_BG), BTN_FG
        pygame.draw.rect(self.screen, bg, btn.rect, border_radius=10)
        pygame.draw.rect(self.screen, BTN_BORDER, btn.rect, width=2, border_radius=10)
        if btn.sublabel and sub_font:
            main = font.render(btn.label, True, fg)
            sub = sub_font.render(btn.sublabel, True, BTN_SUB_FG if not btn.locked else BTN_FG_LOCKED)
            main_rect = main.get_rect(center=(btn.rect.centerx, btn.rect.centery - 9))
            sub_rect = sub.get_rect(center=(btn.rect.centerx, btn.rect.centery + 11))
            self.screen.blit(main, main_rect)
            self.screen.blit(sub, sub_rect)
        else:
            surf = font.render(btn.label, True, fg)
            rect = surf.get_rect(center=btn.rect.center)
            self.screen.blit(surf, rect)

    def draw_menu_side(self):
        self.screen.fill(BG)
        title = self.menu_title_font.render("Which side do you want to play?", True, GOLD)
        rect = title.get_rect(center=(WIN_W // 2, 160))
        self.screen.blit(title, rect)
        for btn in self.buttons:
            self.draw_button(btn, self.menu_font)
        self.draw_level_banner(y=360)

    def draw_level_banner(self, y):
        lvl = self.stats["level"]
        txt = f"Your level: {lvl}   (Hardcore AI unlocks at {HARDCORE_UNLOCK_LEVEL})"
        surf = self.menu_small_font.render(txt, True, PANEL_FG)
        rect = surf.get_rect(center=(WIN_W // 2, y))
        self.screen.blit(surf, rect)
        bar_w, bar_h = 320, 14
        bx = WIN_W // 2 - bar_w // 2
        by = y + 16
        pygame.draw.rect(self.screen, (50, 46, 40), (bx, by, bar_w, bar_h), border_radius=7)
        frac = min(1.0, lvl / HARDCORE_UNLOCK_LEVEL)
        pygame.draw.rect(self.screen, GOLD, (bx, by, int(bar_w * frac), bar_h), border_radius=7)
        stats_txt = f"Games: {self.stats['games']}   W: {self.stats['wins']}  D: {self.stats['draws']}  L: {self.stats['losses']}"
        s2 = self.menu_small_font.render(stats_txt, True, (170, 165, 155))
        r2 = s2.get_rect(center=(WIN_W // 2, by + 34))
        self.screen.blit(s2, r2)

    def draw_menu_mode(self):
        self.screen.fill(BG)
        title = self.menu_title_font.render("Choose your opponent", True, GOLD)
        rect = title.get_rect(center=(WIN_W // 2, 60))
        self.screen.blit(title, rect)
        self.draw_level_banner(y=105)
        for btn in self.buttons:
            self.draw_button(btn, self.menu_font, self.menu_sub_font)

    def draw_menu_locked(self):
        self.screen.fill(BG)
        title = self.menu_title_font.render("HARDCORE AI is locked", True, (206, 120, 110))
        rect = title.get_rect(center=(WIN_W // 2, 220))
        self.screen.blit(title, rect)
        need = HARDCORE_UNLOCK_LEVEL - self.stats["level"]
        msg = f"Reach level {HARDCORE_UNLOCK_LEVEL} to unlock it. {need} levels to go."
        surf = self.menu_font.render(msg, True, PANEL_FG)
        r = surf.get_rect(center=(WIN_W // 2, 280))
        self.screen.blit(surf, r)
        self.draw_level_banner(y=330)
        for btn in self.buttons:
            self.draw_button(btn, self.menu_font)

    # ---------- menus (learn) ----------
    def build_learn_list(self):
        self.buttons = []
        games = self.learn_games
        n = len(games)
        if n == 0:
            self.buttons.append(Button((WIN_W // 2 - 100, 400, 200, 50), "Back", ("back_main", None)))
            return
        per_col = (n + 1) // 2
        col_w, col_gap = 420, 40
        pitch = min(88, (WIN_H - 96 - 74) // per_col)   # room for every row and Back
        row_gap = 10 if pitch >= 60 else 5
        row_h = pitch - row_gap
        grid_w = col_w * 2 + col_gap
        left_x = WIN_W // 2 - grid_w // 2
        start_y = 96
        for i, g in enumerate(games):
            col = i // per_col
            row = i % per_col
            x = left_x + col * (col_w + col_gap)
            y = start_y + row * (row_h + row_gap)
            label = f"{g['name']}  ({g['year']})"
            sub = f"{g['white']} vs {g['black']}  -  {len(g['moves'])} moves  -  difficulty {g['difficulty']}/5"
            self.buttons.append(
                Button((x, y, col_w, row_h), label, ("learn_pick", g["id"]), sublabel=sub)
            )
        bottom_y = start_y + per_col * (row_h + row_gap) + 16
        self.buttons.append(
            Button((WIN_W // 2 - 100, bottom_y, 200, 46), "Back", ("back_main", None))
        )

    def draw_menu_learn_list(self):
        self.screen.fill(BG)
        title = self.menu_title_font.render("Learn: Famous Checkmates", True, GOLD)
        rect = title.get_rect(center=(WIN_W // 2, 36))
        self.screen.blit(title, rect)
        sub = self.menu_small_font.render(
            "Pick a game. It plays itself move by move - pause anytime to study the position.",
            True, PANEL_FG,
        )
        rect2 = sub.get_rect(center=(WIN_W // 2, 64))
        self.screen.blit(sub, rect2)
        for btn in self.buttons:
            self.draw_button(btn, self.menu_font, self.menu_sub_font)

    def handle_menu_click(self, pos):
        for btn in self.buttons:
            if btn.locked:
                if btn.rect.collidepoint(pos):
                    self.build_locked_menu()
                    self.state = "menu_locked"
                continue
            if btn.rect.collidepoint(pos):
                kind, value = btn.action
                if kind == "goto_play":
                    self.build_side_menu()
                    self.state = "menu_side"
                elif kind == "goto_learn":
                    self.build_learn_list()
                    self.state = "menu_learn_list"
                elif kind == "goto_style":
                    self.state = "menu_style"
                elif kind == "goto_coach":
                    self.state = "menu_coach"
                elif kind == "back_main":
                    self.build_main_menu()
                    self.state = "menu_main"
                elif kind == "learn_pick":
                    self.learn_start(value)
                    self.state = "learn_playing"
                elif kind == "side":
                    self.human_color = value
                    self.build_mode_menu()
                    self.state = "menu_mode"
                elif kind == "tier":
                    name, skill, depth = value
                    self.vs_computer = True
                    self.hardcore = False
                    self.tier_name = name
                    self.skill = skill
                    self.depth = depth
                    self._begin_game()
                elif kind == "hardcore":
                    self.vs_computer = True
                    self.hardcore = True
                    self.tier_name = "HARDCORE AI"
                    self._begin_game()
                elif kind == "pvp":
                    self.vs_computer = False
                    self.hardcore = False
                    self._begin_game()
                elif kind == "back":
                    self.build_mode_menu()
                    self.state = "menu_mode"
                return

    def _begin_game(self):
        self.new_game()
        self._start_engine()
        self.coach.new_game(self.board, self.vs_computer, self.human_color)
        self.state = "playing"
        if self.vs_computer and self.board.turn != self.human_color:
            self.maybe_trigger_engine()

    def go_to_menu(self):
        self.coach.stop()
        self.build_main_menu()
        self.state = "menu_main"

    # ---------- Learn / Trainer logic ----------
    def learn_start(self, game_id):
        game = next((g for g in self.learn_games if g["id"] == game_id), None)
        if not game:
            return
        self.learn_game = game
        self.learn_moves_san = game["moves"]
        self.learn_accum_ms = 0
        self.build_learn_controls()
        self.learn_set_ply(0)
        self.learn_playing_auto = True

    def learn_set_ply(self, ply):
        total = len(self.learn_moves_san)
        ply = max(0, min(total, ply))
        board = chess.Board()
        last = None
        for i in range(ply):
            last = board.push_san(self.learn_moves_san[i])
        self.learn_ply = ply
        self.learn_board = board
        self.learn_last_move = last

    def learn_step(self, delta):
        self.learn_set_ply(self.learn_ply + delta)
        if self.learn_ply >= len(self.learn_moves_san):
            self.learn_playing_auto = False

    def learn_toggle_play(self):
        if self.learn_ply >= len(self.learn_moves_san):
            self.learn_set_ply(0)
        self.learn_playing_auto = not self.learn_playing_auto
        self.learn_accum_ms = 0

    def learn_jump_mate(self):
        start = max(0, len(self.learn_moves_san) - LEARN_HIGHLIGHT_LAST)
        self.learn_set_ply(start)
        self.learn_playing_auto = False

    def build_learn_controls(self):
        ox, oy = self.board_origin()
        bar_y = oy + BOARD_SIZE + COORD_MARGIN
        h = STATUS_H - 12
        specs = [
            ("|<<", "learn_start_btn", 50),
            ("<", "learn_back_btn", 50),
            ("Play", "learn_toggle_btn", 64),
            (">", "learn_fwd_btn", 50),
            (">>|", "learn_end_btn", 50),
            ("Mate seq", "learn_mateseq_btn", 92),
            ("Back to list", "learn_tolist_btn", 118),
        ]
        self.learn_buttons = []
        x = 10
        for label, action, w in specs:
            self.learn_buttons.append(
                Button((x, bar_y + 6, w, h), label, (action, None))
            )
            x += w + 8

    def handle_learn_click(self, pos):
        for btn in self.learn_buttons:
            if btn.rect.collidepoint(pos):
                action = btn.action[0]
                if action == "learn_start_btn":
                    self.learn_set_ply(0)
                    self.learn_playing_auto = False
                elif action == "learn_back_btn":
                    self.learn_step(-1)
                    self.learn_playing_auto = False
                elif action == "learn_toggle_btn":
                    self.learn_toggle_play()
                elif action == "learn_fwd_btn":
                    self.learn_step(1)
                    self.learn_playing_auto = False
                elif action == "learn_end_btn":
                    self.learn_set_ply(len(self.learn_moves_san))
                    self.learn_playing_auto = False
                elif action == "learn_mateseq_btn":
                    self.learn_jump_mate()
                elif action == "learn_tolist_btn":
                    self.build_learn_list()
                    self.state = "menu_learn_list"
                return

    def _wrap_text(self, text, font, max_w):
        words = text.split()
        lines = []
        cur = ""
        for w in words:
            trial = (cur + " " + w).strip()
            if font.size(trial)[0] <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def draw_learn_status_bar(self):
        ox, oy = self.board_origin()
        bar_y = oy + BOARD_SIZE + COORD_MARGIN
        pygame.draw.rect(self.screen, STATUS_BG, (0, bar_y, WIN_W, STATUS_H))
        mouse = pygame.mouse.get_pos()
        for btn in self.learn_buttons:
            label = btn.label
            if btn.action[0] == "learn_toggle_btn":
                label = "Pause" if self.learn_playing_auto else "Play"
            hovered = btn.rect.collidepoint(mouse)
            bg = BTN_BG_HOVER if hovered else BTN_BG
            pygame.draw.rect(self.screen, bg, btn.rect, border_radius=6)
            pygame.draw.rect(self.screen, BTN_BORDER, btn.rect, width=1, border_radius=6)
            surf = self.ctrl_font.render(label, True, BTN_FG)
            r = surf.get_rect(center=btn.rect.center)
            self.screen.blit(surf, r)

    def draw_learn_panel(self):
        px = COORD_MARGIN + BOARD_SIZE
        pygame.draw.rect(self.screen, PANEL_BG, (px, 0, SIDE_PANEL_W, WIN_H))
        g = self.learn_game
        if not g:
            return
        title = self.panel_head_font.render(g["name"], True, PANEL_HEAD)
        self.screen.blit(title, (px + 16, 10))
        meta = f"{g['white']} vs {g['black']}  ({g['year']})"
        meta_font = self.menu_small_font
        if meta_font.size(meta)[0] > SIDE_PANEL_W - 24:      # long names
            meta_font = self.menu_sub_font
        surf = meta_font.render(meta, True, PANEL_FG)
        if surf.get_width() > SIDE_PANEL_W - 24:
            surf = pygame.transform.smoothscale(surf, (SIDE_PANEL_W - 24, surf.get_height()))
        self.screen.blit(surf, (px + 16, 38))
        total = len(self.learn_moves_san)
        prog = f"Move {self.learn_ply} / {total}"
        surf2 = self.menu_small_font.render(prog, True, GOLD)
        self.screen.blit(surf2, (px + 16, 60))

        y = 86
        for line in self._wrap_text(g["info"], self.panel_font, SIDE_PANEL_W - 32)[:5]:
            surf3 = self.panel_font.render(line, True, PANEL_FG)
            self.screen.blit(surf3, (px + 16, y))
            y += 20
        y += 6

        highlight_start = max(0, total - LEARN_HIGHLIGHT_LAST)
        if total - LEARN_HIGHLIGHT_LAST >= 6 and self.learn_ply >= highlight_start:
            badge = self.menu_small_font.render("\u2605 FINAL MATING SEQUENCE", True, GOLD)
            self.screen.blit(badge, (px + 16, y))
            y += 24

        pygame.draw.line(self.screen, (60, 55, 48), (px + 14, y), (px + SIDE_PANEL_W - 14, y))
        y += 10

        line_h = 22
        max_lines = max(1, (WIN_H - y - 20) // line_h)
        pairs = []
        for i in range(0, total, 2):
            num = i // 2 + 1
            wm = self.learn_moves_san[i]
            bm = self.learn_moves_san[i + 1] if i + 1 < total else ""
            pairs.append((num, wm, bm))
        current_pair_idx = (self.learn_ply - 1) // 2 if self.learn_ply > 0 else -1
        half = max_lines // 2
        start_idx = max(0, current_pair_idx - half)
        end_idx = min(len(pairs), start_idx + max_lines)
        start_idx = max(0, end_idx - max_lines)
        for idx in range(start_idx, end_idx):
            num, wm, bm = pairs[idx]
            line = f"{num}. {wm}  {bm}"
            color = GOLD if idx == current_pair_idx else PANEL_FG
            surf4 = self.panel_font.render(line, True, color)
            self.screen.blit(surf4, (px + 16, y))
            y += line_h

    def draw_learn_playing(self):
        self.screen.fill(BG)
        self.draw_board(
            board=self.learn_board, last_move=self.learn_last_move,
            selected=None, legal_targets=[],
        )
        self.draw_learn_status_bar()
        self.draw_learn_panel()

    # ---------- board drawing ----------
    def draw_coords(self):
        ox, oy = self.board_origin()
        files = "abcdefgh"
        for i, ch in enumerate(files):
            surf = self.coord_font.render(files[7 - i] if self.board_flipped() else ch, True, COORD_FG)
            x = ox + i * SQ + SQ // 2 - surf.get_width() // 2
            self.screen.blit(surf, (x, oy + BOARD_SIZE + 4))
        for i in range(8):
            surf = self.coord_font.render(str(i + 1 if self.board_flipped() else 8 - i), True, COORD_FG)
            y = oy + i * SQ + SQ // 2 - surf.get_height() // 2
            self.screen.blit(surf, (4, y))

    def draw_board(self, board=None, last_move=None, selected=None, legal_targets=None):
        board = self.board if board is None else board
        last_move = self.last_move if last_move is None else last_move
        selected = self.selected_square if selected is None else selected
        legal_targets = self.legal_targets if legal_targets is None else legal_targets

        if self.use_3d:
            # In 3D your own pieces stand at the front.
            self.board3d.flip = self.board_flipped()
            self.board3d.draw(self.screen, board, last_move, selected, legal_targets)
            return

        ox, oy = self.board_origin()
        light, dark, border = self.style.colors
        pygame.draw.rect(self.screen, border,
                          (ox - 4, oy - 4, BOARD_SIZE + 8, BOARD_SIZE + 8), border_radius=4)
        for rank in range(8):
            for file in range(8):
                square = chess.square(file, rank)
                x, y = self.pixel_from_square(square)
                color = dark if (file + rank) % 2 == 0 else light
                if last_move and square in (last_move.from_square, last_move.to_square):
                    color = LAST_MOVE_COLOR
                if square == selected:
                    color = SELECT_COLOR
                pygame.draw.rect(self.screen, color, (x, y, SQ, SQ))

        king_sq = board.king(board.turn)
        if king_sq is not None and board.is_check():
            x, y = self.pixel_from_square(king_sq)
            pygame.draw.rect(self.screen, CHECK_COLOR, (x, y, SQ, SQ), width=5, border_radius=3)

        dot_surf = pygame.Surface((SQ, SQ), pygame.SRCALPHA)
        pygame.draw.circle(dot_surf, MOVE_DOT, (SQ // 2, SQ // 2), SQ // 8)
        for square in legal_targets:
            x, y = self.pixel_from_square(square)
            self.screen.blit(dot_surf, (x, y))

        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if not piece:
                continue
            x, y = self.pixel_from_square(square)
            self._draw_piece(piece, x, y, self.piece_images, SQ)

        self.draw_coords()

    def _draw_piece(self, piece, x, y, image_set, size):
        key = (piece.symbol().upper(), piece.color)
        if self.images_ok and key in image_set:
            img = image_set[key]
            rect = img.get_rect(center=(x + size // 2, y + size // 2))
            self.screen.blit(img, rect)
        else:
            text = UNICODE_FOR_PANEL[piece.symbol()]
            color = (250, 250, 248) if piece.color == chess.WHITE else (25, 22, 20)
            surf = self.font.render(text, True, color)
            rect = surf.get_rect(center=(x + size // 2, y + size // 2))
            self.screen.blit(surf, rect)

    def draw_status(self):
        ox, oy = self.board_origin()
        bar_y = oy + BOARD_SIZE + COORD_MARGIN
        pygame.draw.rect(self.screen, STATUS_BG, (0, bar_y, WIN_W, STATUS_H))
        msg = self.status_message
        if self.board.is_game_over():
            msg = f"Game over: {self.board.result()}  ({self._outcome_text()})  -  R: new game, M: menu"
        elif self.pending_promotion:
            msg = "Choose promotion piece"
        elif self.engine_thinking:
            msg = "HARDCORE AI is thinking..." if self.hardcore else "Computer is thinking..."
        surf = self.status_font.render(msg, True, STATUS_FG)
        self.screen.blit(surf, (14, bar_y + (STATUS_H - surf.get_height()) // 2))

    def _outcome_text(self):
        outcome = self.board.outcome()
        if not outcome:
            return ""
        if outcome.termination == chess.Termination.CHECKMATE:
            winner = "White" if outcome.winner == chess.WHITE else "Black"
            return f"{winner} wins by checkmate"
        return outcome.termination.name.lower().replace("_", " ")

    def material_diff(self):
        w = sum(PIECE_VALUE[s] for s in self.captured_black)
        b = sum(PIECE_VALUE[s] for s in self.captured_white)
        return w - b

    def draw_panel(self):
        px = COORD_MARGIN + BOARD_SIZE
        pygame.draw.rect(self.screen, PANEL_BG, (px, 0, SIDE_PANEL_W, WIN_H))

        title = self.panel_head_font.render("Moves", True, PANEL_HEAD)
        self.screen.blit(title, (px + 16, 10))
        lvl_txt = self.menu_small_font.render(f"Level {self.stats['level']}", True, GOLD)
        self.screen.blit(lvl_txt, (px + 16, 34))

        diff = self.material_diff()
        y = 62
        mini = int(SQ * 0.4)
        x_cursor = px + 16
        for s in self.captured_black:
            key = (s.upper(), False)
            if self.images_ok and key in self.panel_images:
                img = pygame.transform.smoothscale(self.panel_images[key], (mini, mini))
                self.screen.blit(img, (x_cursor, y))
            x_cursor += mini - 6
        if diff > 0:
            d = self.panel_font.render(f"+{diff}", True, (120, 200, 120))
            self.screen.blit(d, (px + SIDE_PANEL_W - 46, y))
        y += mini + 6
        x_cursor = px + 16
        for s in self.captured_white:
            key = (s.upper(), True)
            if self.images_ok and key in self.panel_images:
                img = pygame.transform.smoothscale(self.panel_images[key], (mini, mini))
                self.screen.blit(img, (x_cursor, y))
            x_cursor += mini - 6
        if diff < 0:
            d = self.panel_font.render(f"+{-diff}", True, (120, 200, 120))
            self.screen.blit(d, (px + SIDE_PANEL_W - 46, y))
        y += mini + 16
        pygame.draw.line(self.screen, (60, 55, 48), (px + 14, y), (px + SIDE_PANEL_W - 14, y))
        y += 10

        line_h = 22
        max_lines = (WIN_H - y - 20) // line_h
        pairs = []
        for i in range(0, len(self.move_history), 2):
            num = i // 2 + 1
            white_m = self.move_history[i]
            black_m = self.move_history[i + 1] if i + 1 < len(self.move_history) else ""
            pairs.append(f"{num}. {white_m}  {black_m}")
        shown = pairs[-max_lines:] if max_lines > 0 else []
        for line in shown:
            surf = self.panel_font.render(line, True, PANEL_FG)
            self.screen.blit(surf, (px + 16, y))
            y += line_h

    def draw_promotion_menu(self):
        if not self.pending_promotion:
            return
        from_sq, to_sq = self.pending_promotion
        color = self.board.turn
        choices = [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]
        box_w, box_h = SQ * len(choices), SQ
        ox, oy = self.pixel_from_square(to_sq)
        bx = min(max(ox - box_w // 2 + SQ // 2, 0), WIN_W - box_w)
        by = oy - SQ if oy - SQ > 0 else oy + SQ
        pygame.draw.rect(self.screen, (250, 250, 245), (bx, by, box_w, box_h), border_radius=6)
        pygame.draw.rect(self.screen, (40, 40, 40), (bx, by, box_w, box_h), width=2, border_radius=6)
        self._promo_rects = []
        for idx, pt in enumerate(choices):
            rx = bx + idx * SQ
            symbol = chess.piece_symbol(pt).upper()
            key = (symbol, color)
            if self.images_ok and key in self.promo_images:
                img = self.promo_images[key]
                rect = img.get_rect(center=(rx + SQ // 2, by + SQ // 2))
                self.screen.blit(img, rect)
            self._promo_rects.append((pygame.Rect(rx, by, SQ, SQ), pt))

    def draw_game_over_overlay(self):
        if not self.board.is_game_over():
            return
        overlay = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        overlay.fill(OVERLAY_BG)
        self.screen.blit(overlay, (0, 0))
        text = self.overlay_font.render("Game over", True, (255, 255, 255))
        rect = text.get_rect(center=(WIN_W // 2, WIN_H // 2 - 36))
        self.screen.blit(text, rect)
        sub = self.overlay_sub_font.render(self._outcome_text(), True, (230, 230, 230))
        rect2 = sub.get_rect(center=(WIN_W // 2, WIN_H // 2 + 4))
        self.screen.blit(sub, rect2)
        if self.last_award_text:
            sub2 = self.overlay_sub_font.render(self.last_award_text, True, GOLD)
            rect3 = sub2.get_rect(center=(WIN_W // 2, WIN_H // 2 + 30))
            self.screen.blit(sub2, rect3)
        sub3 = self.menu_small_font.render("R: new game   M: menu", True, (200, 200, 200))
        rect4 = sub3.get_rect(center=(WIN_W // 2, WIN_H // 2 + 58))
        self.screen.blit(sub3, rect4)

    # ---------- game logic ----------
    def new_game(self):
        self.board = chess.Board()
        self.selected_square = None
        self.legal_targets = []
        self.last_move = None
        self.move_history = []
        self.captured_white = []
        self.captured_black = []
        self.pending_promotion = None
        self.xp_awarded = False
        self.last_award_text = ""
        self.status_message = "New game started"

    def _push_move(self, move):
        is_capture = self.board.is_capture(move)
        captured_symbol = None
        if is_capture:
            if self.board.is_en_passant(move):
                captured_symbol = "p"
            else:
                captured_piece = self.board.piece_at(move.to_square)
                if captured_piece:
                    captured_symbol = captured_piece.symbol().lower()
        san = self.board.san(move)
        mover_color = self.board.turn
        board_before = self.board.copy()
        self.board.push(move)
        self.coach.on_move(board_before, move)
        self.move_history.append(san)
        self.last_move = move
        if captured_symbol:
            if mover_color == chess.WHITE:
                self.captured_black.append(captured_symbol)
            else:
                self.captured_white.append(captured_symbol)
        if self.board.is_game_over():
            self.award_xp_if_needed()

    def award_xp_if_needed(self):
        if self.xp_awarded or not self.vs_computer:
            return
        self.xp_awarded = True
        outcome = self.board.outcome()
        pts = DRAW_PTS
        result_txt = "Draw"
        if outcome and outcome.winner is not None:
            if outcome.winner == self.human_color:
                pts = WIN_PTS
                result_txt = "You won"
                self.stats["wins"] += 1
            else:
                pts = LOSS_PTS
                result_txt = "You lost"
                self.stats["losses"] += 1
        else:
            self.stats["draws"] += 1
        self.stats["games"] += 1
        self.stats["level"] += pts
        save_stats(self.stats)
        self.last_award_text = f"{result_txt}  +{pts} level points  (Level: {self.stats['level']})"

    def handle_click(self, pos):
        if self.pending_promotion:
            for rect, pt in getattr(self, "_promo_rects", []):
                if rect.collidepoint(pos):
                    from_sq, to_sq = self.pending_promotion
                    move = chess.Move(from_sq, to_sq, promotion=pt)
                    self.pending_promotion = None
                    if move in self.board.legal_moves:
                        self._push_move(move)
                        self.maybe_trigger_engine()
                    return
            return

        if self.board.is_game_over():
            return
        if self.vs_computer and self.board.turn != self.human_color:
            return
        if self.engine_thinking:
            return
        square = self.square_from_pixel(*pos)
        if square is None:
            return

        if self.selected_square is None:
            piece = self.board.piece_at(square)
            if piece and piece.color == self.board.turn:
                self.selected_square = square
                self.legal_targets = [
                    m.to_square for m in self.board.legal_moves if m.from_square == square
                ]
        else:
            if square == self.selected_square:
                self.selected_square = None
                self.legal_targets = []
                return
            piece = self.board.piece_at(self.selected_square)
            is_promotion = (
                piece and piece.piece_type == chess.PAWN
                and chess.square_rank(square) in (0, 7)
                and any(m.from_square == self.selected_square and m.to_square == square and m.promotion
                        for m in self.board.legal_moves)
            )
            if is_promotion:
                self.pending_promotion = (self.selected_square, square)
                self.selected_square = None
                self.legal_targets = []
                return
            move = chess.Move(self.selected_square, square)
            if move in self.board.legal_moves:
                self._push_move(move)
                self.selected_square = None
                self.legal_targets = []
                self.maybe_trigger_engine()
            else:
                new_piece = self.board.piece_at(square)
                if new_piece and new_piece.color == self.board.turn:
                    self.selected_square = square
                    self.legal_targets = [
                        m.to_square for m in self.board.legal_moves if m.from_square == square
                    ]
                else:
                    self.selected_square = None
                    self.legal_targets = []

    def maybe_trigger_engine(self):
        if self.board.is_game_over():
            return
        if not self.vs_computer or self.board.turn == self.human_color:
            return
        self.engine_thinking = True
        threading.Thread(target=self._engine_move_worker, daemon=True).start()

    def _engine_move_worker(self):
        try:
            if self.engine:
                result = self.engine.play(self.board, self.engine_limit())
                move = result.move
            else:
                import random
                move = random.choice(list(self.board.legal_moves))
            self.engine_result_q.put(move)
        except Exception as e:
            self.engine_result_q.put(None)
            self.status_message = f"Engine error: {e}"

    def poll_engine(self):
        try:
            move = self.engine_result_q.get_nowait()
        except queue.Empty:
            return
        self.engine_thinking = False
        if move is not None:
            self._push_move(move)

    def run(self):
        if self.state == "menu_main":
            self.build_main_menu()
        elif self.state == "menu_side":
            self.build_side_menu()
        running = True
        while running:
            dt = self.clock.tick(30)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r and self.state == "playing":
                        self._begin_game()
                    elif event.key == pygame.K_b and self.state in ("playing", "learn_playing"):
                        self.set_style(view="2D" if self.use_3d else "3D")
                    elif event.key == pygame.K_t and self.state in ("playing", "learn_playing"):
                        self.style.next_theme()
                        self.set_style()
                    elif event.key == pygame.K_m and self.state == "playing":
                        self.go_to_menu()
                    elif self.state == "learn_playing":
                        if event.key == pygame.K_SPACE:
                            self.learn_toggle_play()
                        elif event.key == pygame.K_RIGHT:
                            self.learn_step(1)
                            self.learn_playing_auto = False
                        elif event.key == pygame.K_LEFT:
                            self.learn_step(-1)
                            self.learn_playing_auto = False
                        elif event.key == pygame.K_HOME:
                            self.learn_set_ply(0)
                            self.learn_playing_auto = False
                        elif event.key == pygame.K_END:
                            self.learn_set_ply(len(self.learn_moves_san))
                            self.learn_playing_auto = False
                        elif event.key == pygame.K_m:
                            self.build_learn_list()
                            self.state = "menu_learn_list"
                elif event.type == pygame.MOUSEMOTION and self.state == "menu_coach":
                    self.coach_menu.drag(event.pos)
                elif event.type == pygame.MOUSEBUTTONUP and self.state == "menu_coach":
                    self.coach_menu.release()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.state == "menu_style":
                        if self.style_menu.press(event.pos):
                            self.go_to_menu()
                    elif self.state == "menu_coach":
                        if self.coach_menu.press(event.pos):
                            self.go_to_menu()
                    elif self.state in ("menu_main", "menu_side", "menu_mode", "menu_locked", "menu_learn_list"):
                        self.handle_menu_click(event.pos)
                    elif self.state == "learn_playing":
                        self.handle_learn_click(event.pos)
                    elif self.state == "playing":
                        self.handle_click(event.pos)

            if self.state == "playing":
                self.poll_engine()

            if self.state == "learn_playing" and self.learn_playing_auto:
                self.learn_accum_ms += dt
                if self.learn_accum_ms >= self.learn_speed_ms:
                    self.learn_accum_ms = 0
                    if self.learn_ply < len(self.learn_moves_san):
                        self.learn_step(1)

            if self.state == "menu_main":
                self.draw_menu_main()
            elif self.state == "menu_side":
                self.draw_menu_side()
            elif self.state == "menu_mode":
                self.draw_menu_mode()
            elif self.state == "menu_locked":
                self.draw_menu_locked()
            elif self.state == "menu_learn_list":
                self.draw_menu_learn_list()
            elif self.state == "learn_playing":
                self.draw_learn_playing()
            elif self.state == "menu_style":
                self.style_menu.draw((BG, GOLD, PANEL_FG, PANEL_BG))
            elif self.state == "menu_coach":
                self.coach_menu.draw((BG, GOLD, PANEL_FG, BTN_SUB_FG))
            else:
                self.screen.fill(BG)
                self.draw_board()
                self.draw_status()
                self.draw_panel()
                self.draw_promotion_menu()
                self.draw_game_over_overlay()

            pygame.display.flip()

        self.coach.close()
        if self.engine:
            self.engine.quit()
        pygame.quit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-menu", action="store_true", help="Skip the menu, start directly")
    parser.add_argument("--level", type=int, default=5, help="(with --no-menu only) Stockfish skill 0-20")
    parser.add_argument("--pvp", action="store_true", help="(with --no-menu only) Two-player mode")
    args = parser.parse_args()

    if args.no_menu:
        gui = ChessGUI(direct_vs_computer=not args.pvp, direct_level=args.level)
    else:
        gui = ChessGUI(direct_vs_computer=None)
    gui.run()


if __name__ == "__main__":
    main()
