#!/usr/bin/env python3
"""
coach.py - spoken chess coach for Matmatov.

Every sentence is built from templates, using python-chess and a separate
Stockfish process. No language model is involved.

Threads (the game window never waits for any of them):
    Analyst  - evaluates positions, in order, and writes the comments
    Speaker  - turns comments into audio and plays them
    synth    - one short-lived thread per sentence being generated

Voice: edge-tts through edge_narrate.py; espeak-ng when that is unavailable.
Audio is cached in cache/ by a hash of the text and voice.

Check the voice on this computer:
    python3 coach.py --check
"""
import asyncio
import hashlib
import json
import math
import os
import queue
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import wave
from collections import deque

import chess
import chess.engine

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(HERE, "cache")
SETTINGS_FILE = os.path.join(HERE, "coach_settings.json")
DEFAULTS = {"enabled": True, "detail": "Normal", "voice": "Male", "volume": 0.8}
DETAILS = ("Short", "Normal", "Detailed")
EDGE_VOICE = {"Male": "en-US-GuyNeural", "Female": "en-US-AriaNeural"}
ESPEAK_VOICE = {"Male": "en-us", "Female": "en-us+f3"}
EDGE_TIMEOUT = 7.0       # seconds before giving up on the online voice
EDGE_RETRY = 60.0        # stay on the offline voice this long after a failure
CACHE_MAX_FILES = 3000
THINK_TIME = 0.35        # seconds of analysis per position
MAX_WORDS = 15

# A double-clicked app does not see Homebrew's folders, where ffmpeg lives.
for _p in ("/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/bin")):
    if os.path.isdir(_p) and _p not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + _p


# ------------------------------------------------------------------ settings
def load_settings():
    s = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        s["enabled"] = bool(data.get("enabled", True))
        if data.get("detail") in DETAILS:
            s["detail"] = data["detail"]
        if data.get("voice") in EDGE_VOICE:
            s["voice"] = data["voice"]
        s["volume"] = max(0.0, min(1.0, float(data.get("volume", 0.8))))
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return s


def save_settings(s):
    try:
        tmp = SETTINGS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(s, f, indent=2)
        os.replace(tmp, SETTINGS_FILE)
    except OSError:
        pass


# --------------------------------------------------------------------- voice
def spoken(text):
    """'e5' -> 'E5', so that a voice reads the letter and then the number."""
    return re.sub(r"\b([a-h])([1-8])\b", lambda m: m.group(1).upper() + m.group(2), text)


class Espeak:
    """espeak-ng through the espeakng-loader package, or the command line."""
    lock = threading.Lock()
    lib = None
    rate = 22050

    @classmethod
    def _load(cls):
        import ctypes
        import espeakng_loader
        lib = ctypes.CDLL(espeakng_loader.get_library_path())
        rate = lib.espeak_Initialize(2, 0, espeakng_loader.get_data_path().encode(), 0)
        if rate <= 0:
            raise RuntimeError("espeak-ng did not start")
        lib.espeak_Synth.argtypes = [
            ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_int,
            ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_uint), ctypes.c_void_p]
        cls.lib, cls.rate = lib, rate

    @classmethod
    def to_wav(cls, text, path, voice):
        with cls.lock:
            try:
                cls._library(text, path, voice)
            except (ImportError, OSError, RuntimeError):
                exe = shutil.which("espeak-ng")
                if not exe:
                    raise RuntimeError("espeak-ng is not installed")
                subprocess.run([exe, "-v", voice, "-s", "160", "-p", "45", "-g", "5",
                                "-w", path, text], check=True, timeout=15,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @classmethod
    def _library(cls, text, path, voice):
        import ctypes
        if cls.lib is None:
            cls._load()
        lib, chunks = cls.lib, []
        lib.espeak_SetVoiceByName(voice.encode())
        # rate, volume, pitch, pitch range, word gap (tuned by ear)
        for pid, value in ((1, 160), (2, 100), (3, 45), (4, 10), (7, 5)):
            lib.espeak_SetParameter(pid, value, 0)
        proto = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short),
                                 ctypes.c_int, ctypes.c_void_p)

        def collect(wav, n, _events):
            if n > 0 and wav:
                chunks.append(ctypes.string_at(wav, n * 2))
            return 0
        cb = proto(collect)
        lib.espeak_SetSynthCallback(cb)
        data = text.encode("utf-8")
        lib.espeak_Synth(data, len(data) + 1, 0, 0, 0, 1, None, None)
        lib.espeak_Synchronize()
        if not chunks:
            raise RuntimeError("espeak-ng returned no audio")
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(cls.rate)
            w.writeframes(b"".join(chunks))


class Voice:
    """Text in, path of a cached audio file out."""

    def __init__(self):
        self.edge_blocked_until = 0.0
        self.last_engine = None
        self.last_error = ""
        os.makedirs(CACHE_DIR, exist_ok=True)
        self._prune()

    @staticmethod
    def _prune():
        try:
            files = [os.path.join(CACHE_DIR, f) for f in os.listdir(CACHE_DIR)]
            for f in files:
                if ".tmp" in f:
                    os.remove(f)
            files = sorted((f for f in files if os.path.isfile(f)), key=os.path.getmtime)
            for f in files[:max(0, len(files) - CACHE_MAX_FILES)]:
                os.remove(f)
        except OSError:
            pass

    @staticmethod
    def cache_path(engine, voice, text, ext):
        key = hashlib.sha256(f"{engine}|{voice}|{text}".encode("utf-8")).hexdigest()[:32]
        return os.path.join(CACHE_DIR, f"{engine}_{key}{ext}")

    def get(self, text, gender):
        text = spoken(text)
        edge = self.cache_path("edge", EDGE_VOICE[gender], text, ".mp3")
        if os.path.isfile(edge):
            self.last_engine = "edge-tts"
            return edge
        if time.monotonic() >= self.edge_blocked_until:
            try:
                self._edge(text, edge, EDGE_VOICE[gender])
                self.last_engine = "edge-tts"
                return edge
            except Exception as e:      # offline, not installed, service error
                self.last_error = f"{type(e).__name__}: {e}"
                self.edge_blocked_until = time.monotonic() + EDGE_RETRY
        esp = self.cache_path("espeak", ESPEAK_VOICE[gender], text, ".wav")
        if not os.path.isfile(esp):
            self._espeak(text, esp, ESPEAK_VOICE[gender])
        self.last_engine = "espeak-ng"
        return esp

    @staticmethod
    def _tmp(path):
        base, ext = os.path.splitext(path)
        return f"{base}.tmp{threading.get_ident()}{ext}"

    def _edge(self, text, path, voice):
        import edge_narrate
        tmp = self._tmp(path)
        polish = shutil.which("ffmpeg") is not None

        async def go():
            await asyncio.wait_for(
                edge_narrate.narrate(text, tmp, voice=voice, polish=polish), EDGE_TIMEOUT)
        try:
            asyncio.run(go())
            if os.path.getsize(tmp) == 0:
                raise RuntimeError("empty audio")
            os.replace(tmp, path)
        finally:
            for f in (tmp, tmp + ".raw.mp3"):
                if os.path.exists(f):
                    os.remove(f)

    def _espeak(self, text, path, voice):
        raw, tmp = self._tmp(path) + ".wav", self._tmp(path)
        try:
            Espeak.to_wav(text, raw, voice)
            if shutil.which("ffmpeg"):
                # No denoiser and no dynamic normalizer: they made the voice warble.
                subprocess.run(
                    ["ffmpeg", "-y", "-i", raw, "-af",
                     "highpass=f=90,equalizer=f=2800:width_type=o:width=2:g=2,"
                     "volume=4dB,alimiter=limit=0.9:level=disabled", "-ar", "44100", tmp],
                    check=True, timeout=15,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                os.replace(tmp, path)
            else:
                os.replace(raw, path)
        finally:
            for f in (raw, tmp):
                if os.path.exists(f):
                    os.remove(f)


class Speaker:
    """Plays comments one after another. A new turn silences the old one."""

    def __init__(self, settings):
        self.settings = settings
        self.voice = Voice()
        self.cv = threading.Condition()
        self.turn = 0
        self.pending = deque()
        self.busy = False
        self.closed = False
        self.sound = None
        self.channel = None
        self.log = []            # (event, detail, time); read by the tests
        threading.Thread(target=self._loop, daemon=True).start()

    def next_turn(self):
        """Stop talking now. Returns the new turn's number."""
        with self.cv:
            self.turn += 1
            self.pending.clear()
            if self.busy:
                self.log.append(("cut", self.turn, time.monotonic()))
            if self.channel is not None:
                try:
                    self.channel.stop()
                except Exception:
                    pass
            return self.turn

    def say(self, turn, sentences):
        if not sentences:
            return
        with self.cv:
            if turn != self.turn or not self.settings["enabled"] or self.closed:
                return
            self.pending.append((turn, list(sentences)))
            while len(self.pending) > 1:     # one comment may wait, never more
                self.pending.popleft()
            self.cv.notify()

    def set_volume(self, v):
        if self.sound is not None:
            self.sound.set_volume(v)

    def close(self):
        self.next_turn()
        with self.cv:
            self.closed = True
            self.cv.notify()

    def _live(self, turn):
        return turn == self.turn and not self.closed and self.settings["enabled"]

    def _synth(self, text, out):
        try:
            out["path"] = self.voice.get(text, self.settings["voice"])
        except Exception as e:
            self.voice.last_engine = None
            self.voice.last_error = f"{type(e).__name__}: {e}"
        out["done"].set()

    def _loop(self):
        while True:
            with self.cv:
                self.busy = False
                while not self.pending and not self.closed:
                    self.cv.wait()
                if self.closed:
                    return
                turn, sentences = self.pending.popleft()
                self.busy = True
            jobs = []
            for text in sentences:           # generate all, play in order
                out = {"done": threading.Event(), "path": None}
                threading.Thread(target=self._synth, args=(text, out), daemon=True).start()
                jobs.append((text, out))
            for text, out in jobs:
                while self._live(turn) and not out["done"].wait(0.03):
                    pass
                if not self._live(turn):
                    break
                if out["path"]:
                    self._play(turn, text, out["path"])

    def _play(self, turn, text, path):
        try:
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            sound = pygame.mixer.Sound(path)
            sound.set_volume(self.settings["volume"])
            with self.cv:
                if not self._live(turn):
                    return
                self.sound = sound
                self.channel = pygame.mixer.find_channel(True)
                self.channel.play(sound)
                self.log.append(("play", text, time.monotonic()))
            end = time.monotonic() + sound.get_length() + 1.0
            while self._live(turn) and self.channel.get_busy() and time.monotonic() < end:
                time.sleep(0.02)
            if not self._live(turn):
                self.channel.stop()
        except Exception as e:
            self.voice.last_error = f"{type(e).__name__}: {e}"


# ------------------------------------------------------------- board helpers
VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5,
         chess.QUEEN: 9, chess.KING: 100}
NAME = chess.PIECE_NAMES
COLOR = {chess.WHITE: "White", chess.BLACK: "Black"}
CENTER = {chess.D4, chess.E4, chess.D5, chess.E5}
MINORS = (chess.KNIGHT, chess.BISHOP)


def say_move(board, move, short=False):
    """Knight to f3 / Bishop takes on e5 / castles kingside."""
    if board.is_castling(move):
        side = "kingside" if chess.square_file(move.to_square) == 6 else "queenside"
        return f"castling {side}"
    piece = NAME[board.piece_type_at(move.from_square)]
    to = chess.square_name(move.to_square)
    text = f"{piece} takes on {to}" if board.is_capture(move) else f"{piece} to {to}"
    if move.promotion and not short:
        text += f", promoting to a {NAME[move.promotion]}"
    return text


def value_at(board, sq):
    p = board.piece_type_at(sq)
    return VALUE[p] if p else 0


def captured_type(board, move):
    if board.is_en_passant(move):
        return chess.PAWN
    return board.piece_type_at(move.to_square) if board.is_capture(move) else None


def exchange(board, sq):
    """Material the side to move wins by starting captures on sq (never < 0)."""
    victim = value_at(board, sq)
    if not victim:
        return 0
    best = None
    for m in board.generate_legal_captures(to_mask=chess.BB_SQUARES[sq]):
        if m.to_square == sq:
            v = value_at(board, m.from_square)
            if best is None or v < best[0]:
                best = (v, m)
    if best is None:
        return 0
    board.push(best[1])
    gain = victim - exchange(board, sq)
    board.pop()
    return max(0, gain)


def as_if_turn(board, color):
    """The same position with color to move; None when that is impossible."""
    b = board.copy(stack=False)
    if b.turn != color:
        if b.is_check():
            return None
        b.push(chess.Move.null())
    return b


def loose_pieces(board, color):
    """Pieces of color the opponent could win right now: [(gain, square)]."""
    b = as_if_turn(board, not color)
    if b is None:
        return []
    out = []
    for sq in chess.SquareSet(b.occupied_co[color]):
        if b.piece_type_at(sq) != chess.KING and b.is_attacked_by(not color, sq):
            g = exchange(b, sq)
            if g > 0:
                out.append((g, sq))
    return sorted(out, reverse=True)


def fork_targets(after, sq):
    """Pieces the piece on sq (which has just moved) really forks."""
    piece = after.piece_at(sq)
    if piece is None or after.is_pinned(piece.color, sq) or exchange(after.copy(stack=False), sq):
        return []
    hits = []
    for t in after.attacks(sq):
        p = after.piece_at(t)
        if p is None or p.color == piece.color or p.piece_type == chess.PAWN:
            continue
        if VALUE[p.piece_type] > VALUE[piece.piece_type] or not after.is_attacked_by(p.color, t):
            hits.append(t)
    hits.sort(key=lambda t: -value_at(after, t))
    return hits if len(hits) >= 2 else []


def pin_by(before, after, sq):
    """(pinned square, shielded square) for a pin made by the slider on sq."""
    piece = after.piece_at(sq)
    if piece.piece_type not in (chess.BISHOP, chess.ROOK, chess.QUEEN):
        return None
    foe = not piece.color
    if exchange(after.copy(stack=False), sq):
        return None
    for t in after.attacks(sq):
        p = after.piece_at(t)
        if not p or p.color != foe or p.piece_type in (chess.PAWN, chess.KING):
            continue
        probe = after.copy(stack=False)
        probe.remove_piece_at(t)
        for s in probe.attacks(sq) - after.attacks(sq):
            q = after.piece_at(s)
            if q and q.color == foe and (q.piece_type == chess.KING or (
                    q.piece_type == chess.QUEEN and VALUE[p.piece_type] < 9
                    and piece.piece_type != chess.QUEEN)):
                return t, s
    return None


def is_passed(board, sq, color):
    f, r = chess.square_file(sq), chess.square_rank(sq)
    for p in board.pieces(chess.PAWN, not color):
        pf, pr = chess.square_file(p), chess.square_rank(p)
        if abs(pf - f) <= 1 and (pr > r if color else pr < r):
            return False
    return True


def phase(board):
    heavy = sum(len(board.pieces(t, c)) * VALUE[t] for c in chess.COLORS
                for t in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN))
    if heavy <= 26:
        return "endgame"
    return "opening" if board.fullmove_number <= 12 else "middlegame"


def home_minors(board, color):
    rank = chess.BB_RANK_1 if color else chess.BB_RANK_8
    return sum(len(board.pieces(t, color) & chess.SquareSet(rank)) for t in MINORS)


# ----------------------------------------------------------------- sentences
class Picker:
    """Random choice that does not repeat a pattern while others are left."""

    def __init__(self):
        self.recent = {}

    def __call__(self, key, options, **kw):
        texts = [o.format(**kw) for o in options]
        ok = [i for i, t in enumerate(texts) if len(t.split()) <= MAX_WORDS]
        if not ok:
            ok = [min(range(len(texts)), key=lambda i: len(texts[i].split()))]
        used = self.recent.setdefault(key, [])
        fresh = [i for i in ok if i not in used]
        if not fresh:
            last = used[-1]
            used.clear()
            fresh = [i for i in ok if i != last] or ok
        i = random.choice(fresh)
        used.append(i)
        return texts[i][:1].upper() + texts[i][1:]


# What a move does. Each fits after "Black ..." and after "it ...".
DOES = {
    "mate": ["delivers checkmate", "ends the game with checkmate", "is checkmate"],
    "promote": ["promotes a pawn to a {new}", "turns a pawn into a {new}",
                "gets a new {new} on the board"],
    "castle": ["castles to keep the king safe", "brings the king to safety by castling",
               "castles and connects the king with a rook"],
    "win": ["wins the {victim} on {to}", "picks up the {victim} on {to}",
            "grabs the {victim} on {to}"],
    "recapture": ["recaptures on {to}", "takes back on {to}", "wins the material back on {to}"],
    "trade": ["trades a {own} for a {victim}", "exchanges the {own} for a {victim}",
              "offers a trade by taking the {victim} on {to}"],
    "swap": ["trades {victim}s", "exchanges {victim}s", "swaps {victim}s on {to}"],
    "sacrifice": ["gives up the {own} for the {victim} on {to}",
                  "sacrifices the {own} on {to}", "invests the {own} to open the position"],
    "fork": ["forks {a} and {b}", "attacks {a} and {b} at once",
             "hits two targets, {a} and {b}"],
    "pin": ["pins {a} to {b}", "freezes {a} in front of {b}",
            "ties {a} down in front of {b}"],
    "check": ["gives check", "puts the king in check", "checks the king"],
    "attack": ["attacks {a} on {at}", "threatens to take {a} on {at}",
               "puts pressure on {a} on {at}"],
    "save": ["moves the {own} out of danger", "brings the {own} to a safer square",
             "gets the {own} away from an attack"],
    "defend": ["protects {a} on {at}", "adds a defender to {a} on {at}",
               "guards {a} on {at}"],
    "center": ["claims space in the center", "puts a pawn in the center",
               "fights for the central squares"],
    "develop": ["develops the {own}", "brings the {own} into the game",
                "gets the {own} off the back rank"],
    "file": ["puts the rook on an open file", "gives the rook an open file",
             "takes control of an open file"],
    "passed": ["pushes a passed pawn", "moves a passed pawn closer to promotion",
               "advances a passed pawn"],
    "king": ["brings the king closer to the center", "activates the king for the endgame",
             "uses the king as a fighting piece"],
}
NAMES_ITS_SQUARE = {"mate", "promote", "castle", "win", "recapture", "trade", "swap",
                    "sacrifice"}

T = {
    "good": ["Good move, it {does}.", "Nice, that {does}.", "Well played, this {does}.",
             "I like it, this {does}."],
    "good_plain": ["Good, solid move.", "That works well.", "A sensible move.",
                   "A reasonable choice."],
    "best": ["Excellent, the best move here. It {does}.", "Exactly right. It {does}.",
             "Great find. It {does}."],
    "best_plain": ["Excellent, that was the best move.", "Exactly right, the strongest choice.",
                   "Great find, nothing was better."],
    "inaccuracy": ["Playable, but {best} was a little better.",
                   "Not bad, though {best} was more accurate.",
                   "That is okay, but {best} was stronger."],
    "mistake": ["That is a mistake, because {why}.", "Careful, that is a mistake: {why}.",
                "Not the best idea, because {why}."],
    "blunder": ["That is a blunder, because {why}.", "Ouch, a big mistake: {why}.",
                "That is a serious error, because {why}."],
    "missed_mate": ["You missed checkmate: {best} ends the game.",
                    "Look again, {best} was checkmate.", "So close, {best} was checkmate."],
    "better": ["Better was {best}, which {does}.", "Instead, {best} {does}.",
               "Try {best} next time, it {does}."],
    "short_bad": ["{grade}: {best} was better, it {does}.",
                  "{grade}. Instead, {best} {does}.", "{grade}: {best} {does}."],
    "foe": ["{foe} {does}.", "With {move}, {foe} {does}.", "{foe} plays {move} and {does}.",
            "{move}: this {does}."],
    "foe_capture": ["{foe} {does}.", "Now {foe} {does}.", "Here {foe} {does}."],
    "foe_quiet": ["{foe} continues with {move}.", "{foe} plays {move}.",
                  "{foe} answers with {move}.", "Here comes {move} from {foe}."],
    "mate_threat": ["Careful, {foe} threatens checkmate with {move}.",
                    "Warning: {move} would be checkmate.",
                    "Watch out, {foe} wants {move}, and that is mate."],
    "forced_mate": ["Danger, {foe} has a forced checkmate. Defend your king.",
                    "Be very careful, your king is close to being mated.",
                    "Your king is in serious danger here."],
    "in_check": ["Move the king, block the check, or capture the attacker.",
                 "You must answer the check before anything else.",
                 "First, deal with the check."],
    "under_attack": ["Defend it or move it away.", "Make sure it is protected.",
                     "Do not leave it there without help."],
    "loose": ["Your {own} on {at} is in danger.", "Watch your {own} on {at}, it can be taken.",
              "Look after your {own} on {at}."],
    "fork_threat": ["Watch out for {move}, it would fork {a} and {b}.",
                    "{foe} may fork {a} and {b} with {move}.",
                    "Beware of {move}, forking {a} and {b}."],
    "fork_help": ["Save the more valuable piece first.", "Look for a move that rescues both.",
                  "See if you can capture the attacker."],
    "pin_help": ["A pinned piece is a poor defender.", "Try to break the pin soon.",
                 "Do not count on that piece for now."],
    "foe_error": ["That was a mistake. Look for a strong reply.",
                  "{foe} slipped here. Can you punish it?",
                  "This gives you a chance. Look carefully."],
    "tip_castle": ["You can castle now to protect your king.", "Think about castling soon.",
                   "Castling would make your king safer."],
    "tip_develop": ["Bring out your knights and bishops.", "Try to develop a new piece each move.",
                    "Your pieces on the back rank want to join."],
    "tip_center": ["Try to place a pawn in the center.", "Fight for the central squares.",
                   "Control of the center gives your pieces room."],
    "tip_king": ["In the endgame, your king should become active.",
                 "Walk your king toward the center now.", "Use your king, it is strong in endgames."],
    "tip_passed": ["Your pawn on {at} is passed. Try to promote it.",
                   "Push your passed pawn on {at} when it is safe.",
                   "Support your passed pawn on {at} with your pieces."],
    "tip_plan": ["Before you move, check every capture and check.",
                 "Ask yourself what your opponent wants.", "Improve your least active piece."],
    "eval_up": ["You are clearly better here.", "You have the upper hand.",
                "Your position is winning, stay careful."],
    "eval_down": ["You are under pressure, so defend patiently.", "Your position is difficult, stay alert.",
                  "Look for ways to make things complicated."],
    "eval_even": ["The position is about equal.", "Both sides have chances here.",
                  "Nobody has a clear advantage."],
    "end_win": ["Well done, you won the game!", "Congratulations, you win!", "Great game, the win is yours!"],
    "end_loss": ["You lost this one, but there is something to learn.",
                 "Not this time. Let us look back.", "A tough loss. Here is the review."],
    "end_draw": ["The game is a draw.", "It ends in a draw.", "Neither side wins, it is a draw."],
    "end_pvp": ["{foe} wins the game.", "The game goes to {foe}.", "Victory for {foe}."],
    "sum_best": ["{who} best move was {move}, on move {n}.", "The highlight was {move}, on move {n}.",
                 "The strongest moment was {move}, on move {n}."],
    "sum_worst": ["{who} biggest mistake was {move}, on move {n}.",
                  "The most costly move was {move}, on move {n}.",
                  "Things went wrong with {move}, on move {n}."],
    "sum_clean": ["There were no serious mistakes. Very solid play.", "You avoided every big mistake.",
                  "No blunders at all, keep that up."],
}
LESSONS = {
    "material": ["Lesson: before each move, check that all your pieces are safe.",
                 "Lesson: look at what your opponent can capture next.",
                 "Lesson: count attackers and defenders before you move."],
    "mate": ["Lesson: always look at threats against your king first.",
             "Lesson: give your king an escape square in time.",
             "Lesson: check every possible check before you move."],
    "fork": ["Lesson: watch for one piece attacking two of yours.",
             "Lesson: knights love forks, so watch their jumps.",
             "Lesson: avoid placing two valuable pieces on forking squares."],
    "missed": ["Lesson: look for captures and checks before quiet moves.",
               "Lesson: when you see a good move, look for a better one.",
               "Lesson: check whether your opponent has left something undefended."],
    "general": ["Lesson: take a moment to compare two candidate moves.",
                "Lesson: ask what each move changes on the board.",
                "Lesson: improve your worst piece when nothing is urgent."],
}


def whose(board, sq, me):
    p = board.piece_at(sq)
    return f"{'your' if p.color == me else 'the'} {NAME[p.piece_type]}"


def purpose(before, move, me):
    """What the move does, most important first: [(tag, words)]."""
    mover = before.turn
    piece = before.piece_type_at(move.from_square)
    after = before.copy(stack=False)
    after.push(move)
    to = move.to_square
    w = {"to": chess.square_name(to), "own": NAME[piece]}
    out = []
    if after.is_checkmate():
        return [("mate", w)]
    if move.promotion:
        out.append(("promote", dict(w, new=NAME[move.promotion])))
    if before.is_castling(move):
        return out + [("castle", w)]
    victim = captured_type(before, move)
    if victim:
        w["victim"] = NAME[victim]
        prev = before.move_stack[-1] if before.move_stack else None
        lost = exchange(after.copy(stack=False), to)
        net = VALUE[victim] - lost
        if prev and prev.to_square == to and _was_capture(before):
            tag = "recapture"
        elif net > 0 and lost == 0:
            tag = "win"
        elif net < 0:
            tag = "sacrifice"
        else:
            tag = "swap" if victim == piece else "trade"
        out.append((tag, w))
    fork = fork_targets(after, to)
    if fork:
        out.insert(0, ("fork", dict(w, a=whose(after, fork[0], me), b=whose(after, fork[1], me),
                                    squares=fork)))
    pin = pin_by(before, after, to)
    if pin:
        out.append(("pin", dict(w, a=whose(after, pin[0], me), b=whose(after, pin[1], me))))
    if after.is_check():
        out.append(("check", w))
    old = {s for _, s in loose_pieces(before, not mover)}
    new = [(g, s) for g, s in loose_pieces(after, not mover) if s not in old]
    if new and not (pin and new[0][1] == pin[0]):
        s = new[0][1]
        out.append(("attack", dict(w, a=whose(after, s, me), at=chess.square_name(s), sq=s)))
    was_loose = {s: g for g, s in loose_pieces(before, mover)}
    now_loose = {s for _, s in loose_pieces(after, mover)}
    if not victim and piece != chess.KING and move.from_square in was_loose and to not in now_loose:
        out.append(("save", w))
    helped = [s for s in was_loose if s != move.from_square and s not in now_loose
              and s in after.attacks(to)]
    if helped:
        s = helped[0]
        out.append(("defend", dict(w, a=whose(after, s, me), at=chess.square_name(s))))
    ph = phase(before)
    if piece == chess.PAWN and to in CENTER and ph == "opening":
        out.append(("center", w))
    back = 0 if mover else 7
    if piece in MINORS and ph != "endgame" and chess.square_rank(move.from_square) == back \
            and chess.square_rank(to) != back:
        out.append(("develop", w))
    if piece == chess.ROOK:
        f = chess.BB_FILES[chess.square_file(to)]
        if not after.pawns & f and before.pawns and \
                chess.square_file(move.from_square) != chess.square_file(to):
            out.append(("file", w))
    if piece == chess.PAWN and not move.promotion and is_passed(after, to, mover) and ph != "opening":
        out.append(("passed", w))
    if piece == chess.KING and ph == "endgame":
        def far(s):
            return max(abs(chess.square_file(s) - 3.5), abs(chess.square_rank(s) - 3.5))
        if far(to) < far(move.from_square):
            out.append(("king", w))
    return out


def _was_capture(board):
    return getattr(board, "coach_last_was_capture", False)


# ------------------------------------------------------------------- analyst
def win_pct(score):
    cp = max(-10000, min(10000, score.score(mate_score=10000)))
    return 100.0 / (1.0 + math.exp(-0.00368208 * cp))


class Analyst:
    """Writes the comments. Knows chess and templates, nothing about audio."""

    def __init__(self, engine_path):
        self.engine_path = engine_path
        self.engine = None
        self.failures = 0
        self.pick = Picker()
        self.reset(None)

    def reset(self, human):
        """human: the player's color, or None when two people play."""
        self.human = human
        self.records = []
        self.evals = {}
        self.tips = {}
        self.warned = set()

    # -- engine
    def evaluate(self, board):
        """[(score for the side to move, best line)], best first; [] if unavailable."""
        key = board.fen()
        if key in self.evals:
            return self.evals[key]
        if board.is_game_over() or not self.engine_path or self.failures >= 3:
            return []
        try:
            if self.engine is None:
                self.engine = chess.engine.SimpleEngine.popen_uci(self.engine_path)
                self.engine.configure({"Threads": 1, "Hash": 32})
            infos = self.engine.analyse(
                board, chess.engine.Limit(time=THINK_TIME, depth=20), multipv=2)
            res = [(i["score"].pov(board.turn), i["pv"]) for i in infos if i.get("pv")]
        except Exception:
            self.failures += 1
            self.close()
            return []
        if len(self.evals) > 8:
            self.evals.clear()
        self.evals[key] = res
        return res

    def close(self):
        if self.engine is not None:
            try:
                self.engine.quit()
            except Exception:
                pass
            self.engine = None

    # -- comments
    def grade(self, before, move, after):
        """Compare the evaluation before and after a move."""
        rec = {"color": before.turn, "n": before.fullmove_number, "loss": 0.0, "gap": 0.0,
               "move": say_move(before, move, short=True), "best": None, "why": "general",
               "grade": None, "win": 50.0}
        pre = self.evaluate(before)
        if not pre:
            return rec, []
        top = win_pct(pre[0][0])
        rec["best"] = pre[0][1][0]
        if len(pre) > 1:
            rec["gap"] = top - win_pct(pre[1][0])
        post = self.evaluate(after)
        if after.is_checkmate():
            now = 100.0
        elif post:
            now = 100.0 - win_pct(post[0][0])
        elif after.is_game_over():
            now = 50.0
        else:
            return rec, []
        loss = 0.0 if move == rec["best"] else max(0.0, top - now)
        rec["loss"], rec["win"] = loss, now
        rec["grade"] = ("blunder" if loss >= 20 else "mistake" if loss >= 10 else
                        "inaccuracy" if loss >= 5 else "best"
                        if move == rec["best"] and rec["gap"] >= 8 else "good")
        return rec, post

    def _phrase(self, tag, w):
        s = self.pick("does_" + tag, DOES[tag], **w)
        return s[:1].lower() + s[1:]

    def _why_bad(self, before, after, post, rec, me):
        """The reason a move is bad, as a clause, and the kind of lesson."""
        foe = COLOR[not me]
        if post:
            score, line = post[0]
            reply = line[0]
            if score.is_mate() and score.mate() > 0:
                return "it allows a forced checkmate", "mate"
            tail = after.copy(stack=False)
            tail.push(reply)
            victim = captured_type(after, reply)
            if victim and VALUE[victim] - exchange(tail.copy(stack=False), reply.to_square) > 0:
                sq = chess.square_name(reply.to_square)
                return f"{foe} can take your {NAME[victim]} on {sq}", "material"
            hit = fork_targets(tail, reply.to_square)
            if hit:
                a, b = (whose(tail, s, me) for s in hit[:2])
                return f"{foe} can now fork {a} and {b}", "fork"
        tags = purpose(before, rec["best"], me)
        if tags and tags[0][0] == "mate":
            return "you missed a checkmate", "missed"
        if tags and tags[0][0] == "win":
            return f"you missed a free {tags[0][1]['victim']}", "missed"
        return self.pick("vague", ["it gives {foe} a stronger position",
                                   "it makes your position weaker",
                                   "it lets {foe} take over"], foe=foe).replace("It ", "it ", 1), "general"

    def player_comment(self, before, move, after, detail):
        me = before.turn
        rec, post = self.grade(before, move, after)
        self.records.append(rec)
        if after.is_game_over():
            return []
        g = rec["grade"]
        pre = self.evaluate(before)
        if g in ("good", "best", "inaccuracy") and pre[0][0].is_mate() and pre[0][0].mate() == 1:
            rec["why"] = "missed"
            return [self.pick("missed_mate", T["missed_mate"],
                              best=say_move(before, pre[0][1][0], short=True))]
        if g in ("blunder", "mistake"):
            why, rec["why"] = self._why_bad(before, after, post, rec, me)
            best = say_move(before, rec["best"], short=True)
            tags = purpose(before, rec["best"], me)
            does = self._phrase(*tags[0]) if tags else self.pick(
                "keeps", ["keeps your position healthy", "holds everything together",
                          "leaves you in better shape"]).lower()
            if detail == "Short":
                return [self.pick("short_bad", T["short_bad"], grade=g.capitalize(),
                                  best=best, does=does)]
            return [self.pick(g, T[g], why=why), self.pick("better", T["better"], best=best, does=does)]
        if g == "inaccuracy" and detail != "Short":
            return [self.pick("inaccuracy", T["inaccuracy"],
                              best=say_move(before, rec["best"], short=True))]
        tags = purpose(before, move, me)
        kind = "best" if g == "best" else "good"
        if detail == "Short" or not tags:
            return [self.pick(kind + "_plain", T[kind + "_plain"])]
        line = self.pick(kind, T[kind], does=self._phrase(*tags[0]))
        if detail == "Detailed" and kind == "good" and g:
            mood = "eval_up" if rec["win"] >= 70 else "eval_down" if rec["win"] <= 30 else "eval_even"
            if self._due(mood, before.fullmove_number, 6):
                return [line, self.pick(mood, T[mood])]
        return [line]

    def _due(self, key, n, gap):
        if n - self.tips.get(key, -99) < gap:
            return False
        self.tips[key] = n
        return True

    def rival_comment(self, before, move, after, detail):
        me = not before.turn
        foe = COLOR[before.turn]
        rec, post = self.grade(before, move, after)
        self.records.append(rec)
        if after.is_game_over():
            return []
        tags = purpose(before, move, me)
        name = say_move(before, move)
        if tags:
            tag, w = tags[0]
            # A check that also wins or attacks something: name the bigger point.
            key = "foe_capture" if tag in NAMES_ITS_SQUARE or w["own"] == "king" else "foe"
            first = self.pick(key, T[key], foe=foe, move=name, does=self._phrase(tag, w))
        else:
            tag, w = None, {}
            first = self.pick("foe_quiet", T["foe_quiet"], foe=foe, move=name)
        urgent, warning = self.threats(after, me, post, tag, w, detail)
        if detail == "Short":
            return [warning if urgent and warning else first]
        second = warning
        if not second and rec["grade"] in ("blunder", "mistake"):
            second = self.pick("foe_error", T["foe_error"], foe=foe)
        if not second:
            second = self.tip(after, me, detail)
        return [first, second] if second else [first]

    def threats(self, board, me, post, tag, w, detail):
        """(urgent, sentence) about what threatens the player to move."""
        foe = COLOR[not me]
        forced = bool(post) and post[0][0].is_mate() and post[0][0].mate() < 0
        if board.is_check():
            if forced:
                return True, self.pick("forced_mate", T["forced_mate"], foe=foe)
            return False, self.pick("in_check", T["in_check"])
        b = as_if_turn(board, not me)
        fork = None
        for m in list(b.legal_moves):
            b.push(m)
            mate = b.is_checkmate()
            b.pop()
            if mate:
                return True, self.pick("mate_threat", T["mate_threat"], foe=foe,
                                       move=say_move(b, m, short=True))
        if forced:
            return True, self.pick("forced_mate", T["forced_mate"], foe=foe)
        if tag == "fork":
            return False, self.pick("fork_help", T["fork_help"])
        if tag == "attack":
            return False, self.pick("under_attack", T["under_attack"])
        floor = 1 if detail == "Detailed" else 2
        loose = {s for g, s in loose_pieces(board, me) if g >= floor}
        self.warned &= loose                 # forget dangers that are gone
        for s in sorted(loose - self.warned, key=lambda s: -value_at(board, s)):
            self.warned.add(s)
            return value_at(board, s) >= 3, self.pick(
                "loose", T["loose"], own=NAME[board.piece_type_at(s)], at=chess.square_name(s))
        if tag == "pin":
            return False, self.pick("pin_help", T["pin_help"])
        for m in list(b.legal_moves):
            if b.piece_type_at(m.from_square) in (chess.KNIGHT, chess.PAWN) and not m.promotion:
                nxt = b.copy(stack=False)
                nxt.push(m)
                hit = fork_targets(nxt, m.to_square)
                if hit and value_at(nxt, hit[1]) >= 5:
                    fork = (m, whose(nxt, hit[0], me), whose(nxt, hit[1], me))
                    break
        if fork and self._due("fork_threat", board.fullmove_number, 3):
            return True, self.pick("fork_threat", T["fork_threat"], foe=foe, a=fork[1], b=fork[2],
                                   move=say_move(b, fork[0], short=True))
        return False, None

    def tip(self, board, me, detail):
        n = board.fullmove_number
        if not self._due("any", n, 2 if detail == "Detailed" else 3):
            return None
        ph, options = phase(board), []
        if ph == "opening":
            if any(board.is_castling(m) for m in board.legal_moves):
                options.append(("tip_castle", {}))
            if not any(board.piece_at(s) == chess.Piece(chess.PAWN, me) for s in CENTER):
                options.append(("tip_center", {}))
            if home_minors(board, me) >= 2:
                options.append(("tip_develop", {}))
        elif ph == "endgame":
            passed = [s for s in board.pieces(chess.PAWN, me) if is_passed(board, s, me)]
            if passed:
                s = max(passed, key=lambda s: chess.square_rank(s) if me else -chess.square_rank(s))
                options.append(("tip_passed", {"at": chess.square_name(s)}))
            if chess.square_rank(board.king(me)) in ((0, 1) if me else (6, 7)):
                options.append(("tip_king", {}))
        if detail == "Detailed":
            options.append(("tip_plan", {}))
        for key, kw in options:
            if self._due(key, n, 6):
                return self.pick(key, T[key], **kw)
        self.tips.pop("any", None)
        return None

    def summary(self, board):
        outcome = board.outcome()
        me = self.human
        if outcome.winner is None:
            out = [self.pick("end_draw", T["end_draw"])]
        elif me is None:
            out = [self.pick("end_pvp", T["end_pvp"], foe=COLOR[outcome.winner])]
        else:
            key = "end_win" if outcome.winner == me else "end_loss"
            out = [self.pick(key, T[key])]
        mine = [r for r in self.records if r["grade"] and (me is None or r["color"] == me)]
        if not mine:
            return out + [self.pick("lesson", LESSONS["general"])]

        def who(r):
            return "Your" if me is not None else COLOR[r["color"]] + "'s"
        fine = [r for r in mine if r["loss"] < 5]
        if fine:
            r = max(fine, key=lambda r: (r["gap"] if r["grade"] == "best" else -r["loss"]))
            out.append(self.pick("sum_best", T["sum_best"], who=who(r), move=r["move"], n=r["n"]))
        worst = max(mine, key=lambda r: r["loss"])
        if worst["loss"] >= 10:
            out.append(self.pick("sum_worst", T["sum_worst"], who=who(worst),
                                 move=worst["move"], n=worst["n"]))
            out.append(self.pick("lesson_" + worst["why"], LESSONS[worst["why"]]))
        else:
            if me is not None:
                out.append(self.pick("sum_clean", T["sum_clean"]))
            out.append(self.pick("lesson_general", LESSONS["general"]))
        return out


# --------------------------------------------------------------------- coach
class Coach:
    """What chess_gui.py talks to. Every method returns at once."""

    def __init__(self, engine_path):
        self.settings = load_settings()
        self.speaker = Speaker(self.settings)
        self.analyst = Analyst(engine_path)
        self.jobs = queue.Queue()
        self.game = 0
        self.vs_computer = True
        self.human = chess.WHITE
        self.last_capture = False
        self.turn = 0
        self.errors = []
        self.worker = threading.Thread(target=self._loop, daemon=True)
        self.worker.start()

    # -- called by the game
    def new_game(self, board, vs_computer, human_color):
        self.game += 1
        self.vs_computer, self.human = vs_computer, human_color
        self.last_capture = False
        self.turn = self.speaker.next_turn()
        self.jobs.put(("new", self.game, human_color if vs_computer else None, board.copy()))

    def on_move(self, before, move):
        """before: a copy of the board from just before the move."""
        before.coach_last_was_capture = self.last_capture
        self.last_capture = before.is_capture(move)
        rival = self.vs_computer and before.turn != self.human
        # Your own move silences everything. The computer's quick reply lets the
        # comment on your move finish; its own comment waits behind it.
        if not rival:
            self.turn = self.speaker.next_turn()
        self.jobs.put(("move", self.game, before, move, rival, self.turn))

    def stop(self):
        """Leaving the game screen."""
        self.game += 1
        self.turn = self.speaker.next_turn()

    def close(self):
        self.stop()
        self.speaker.close()
        self.jobs.put(None)
        self.worker.join(2.0)

    def change(self, **kw):
        voice = kw.get("voice", self.settings["voice"]) != self.settings["voice"]
        self.settings.update(kw)
        save_settings(self.settings)
        self.speaker.set_volume(self.settings["volume"])
        if not self.settings["enabled"]:
            self.speaker.next_turn()
        elif voice or kw.get("enabled"):
            self.sample()

    def sample(self):
        self.speaker.say(self.speaker.next_turn(), ["Hello, I am your chess coach."])

    # -- analysis thread
    def _loop(self):
        while True:
            job = self.jobs.get()
            if job is None:
                self.analyst.close()
                return
            if job[1] != self.game or not self.settings["enabled"]:
                if job[0] == "new" and job[1] == self.game:
                    self.analyst.reset(job[2])
                continue
            try:
                if job[0] == "new":
                    self.analyst.reset(job[2])
                    self.analyst.evaluate(job[3])
                else:
                    self._comment(*job[1:])
            except Exception as e:               # a comment must never break a game
                self.errors.append(repr(e))
                del self.errors[:-20]

    def _comment(self, game, before, move, rival, turn):
        after = before.copy()
        after.push(move)
        make = self.analyst.rival_comment if rival else self.analyst.player_comment
        lines = make(before, move, after, self.settings["detail"])
        if after.is_game_over():
            lines = self.analyst.summary(after)
        if game == self.game:
            self.speaker.say(turn, lines)


# ------------------------------------------------------------ settings screen
class _Btn:
    def __init__(self, rect, label, change):
        import pygame
        self.rect, self.label, self.change = pygame.Rect(rect), label, change
        self.locked, self.sublabel = False, ""


class CoachMenu:
    """The Coach Settings screen. Borrows fonts and buttons from ChessGUI."""

    def __init__(self, gui, width):
        import pygame
        self.gui, self.coach, self.cx = gui, gui.coach, width // 2
        self.rows = [
            ("Coach Voice", "enabled", [("On", True), ("Off", False)], 170),
            ("Detail", "detail", [(d, d) for d in DETAILS], 250),
            ("Voice", "voice", [("Male", "Male"), ("Female", "Female")], 330),
        ]
        self.buttons = []
        for _, key, options, y in self.rows:
            for i, (label, value) in enumerate(options):
                self.buttons.append(_Btn((self.cx - 90 + i * 140, y, 128, 48), label, {key: value}))
        self.track = pygame.Rect(self.cx - 90, 430, 408, 8)
        self.back = _Btn((self.cx - 100, 530, 200, 46), "Back", None)
        self.dragging = False

    def draw(self, colors):
        import pygame
        g, s = self.gui, self.coach.settings
        bg, gold, fg, dim = colors
        g.screen.fill(bg)
        title = g.menu_title_font.render("Coach Settings", True, gold)
        g.screen.blit(title, title.get_rect(center=(self.cx, 90)))
        for label, _, _, y in self.rows + [("Volume", None, None, 410)]:
            surf = g.menu_font.render(label, True, fg)
            g.screen.blit(surf, surf.get_rect(midright=(self.cx - 120, y + 24)))
        for b in self.buttons:
            g.draw_button(b, g.menu_font)
            key, value = next(iter(b.change.items()))
            if s[key] == value:
                pygame.draw.rect(g.screen, gold, b.rect, width=3, border_radius=10)
        pygame.draw.rect(g.screen, (70, 64, 55), self.track, border_radius=4)
        x = self.track.x + int(self.track.w * s["volume"])
        pygame.draw.rect(g.screen, gold, (self.track.x, self.track.y, x - self.track.x, 8), border_radius=4)
        pygame.draw.circle(g.screen, gold, (x, self.track.centery), 12)
        pct = g.menu_small_font.render(f"{round(s['volume'] * 100)}%", True, fg)
        g.screen.blit(pct, pct.get_rect(center=(self.track.centerx, 462)))
        v = self.coach.speaker.voice
        note = f"Voice engine: {v.last_engine}" if v.last_engine else (
            "No voice available. Run: python3 coach.py --check" if v.last_error else "")
        surf = g.menu_small_font.render(note, True, dim)
        g.screen.blit(surf, surf.get_rect(center=(self.cx, 500)))
        g.draw_button(self.back, g.menu_font)

    def _slide(self, x):
        v = max(0.0, min(1.0, (x - self.track.x) / self.track.w))
        self.coach.settings["volume"] = round(v, 2)
        self.coach.speaker.set_volume(v)

    def press(self, pos):
        """Returns True when Back was clicked."""
        if self.back.rect.collidepoint(pos):
            self.coach.speaker.next_turn()
            return True
        if self.track.inflate(24, 32).collidepoint(pos):
            self.dragging = True
            self._slide(pos[0])
        for b in self.buttons:
            if b.rect.collidepoint(pos):
                self.coach.change(**b.change)
        return False

    def drag(self, pos):
        if self.dragging:
            self._slide(pos[0])

    def release(self):
        if self.dragging:
            self.dragging = False
            self.coach.change(volume=self.coach.settings["volume"])
            self.coach.sample()


# --------------------------------------------------------------- voice check
def check():
    import pygame
    pygame.mixer.init()
    v = Voice()
    print("ffmpeg:   ", shutil.which("ffmpeg") or "NOT FOUND (audio plays without the filter chain)")
    line = "Knight to e5 forks the king and the rook."
    for name, fn, ext in (("edge-tts", v._edge, ".mp3"), ("espeak-ng", v._espeak, ".wav")):
        for gender in ("Male", "Female"):
            voice = (EDGE_VOICE if name == "edge-tts" else ESPEAK_VOICE)[gender]
            path = os.path.join(CACHE_DIR, f"check_{name}_{gender}{ext}")
            try:
                fn(spoken(line), path, voice)
                snd = pygame.mixer.Sound(path)
                print(f"{name:10}{gender:7} OK, {snd.get_length():.1f} s")
                snd.play()
                time.sleep(snd.get_length() + 0.4)
            except Exception as e:
                print(f"{name:10}{gender:7} FAILED: {type(e).__name__}: {e}")
    print("If one failed, run:  python3 -m pip install edge-tts espeakng-loader")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        print(__doc__)
