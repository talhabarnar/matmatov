#!/usr/bin/env python3
"""
Terminal satranç uygulaması - Stockfish motoruna karşı veya insan-insan.
Kullanim:
    python3 chess_app.py            -> Stockfish'e karsi oyna (varsayilan seviye 5)
    python3 chess_app.py --level 10 -> Stockfish zorluk seviyesi (0-20)
    python3 chess_app.py --pvp      -> Iki oyuncu, ayni klavyeden
"""
import argparse
import os
import sys
import shutil
import subprocess

try:
    import chess
    import chess.engine
except ImportError:
    print("python-chess kurulu degil. Once sunu calistir:")
    print("  pip3 install python-chess")
    sys.exit(1)

UNICODE_PIECES = {
    "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
    "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚",
}

def find_stockfish():
    # Once yanimizdaki klasore bak, sonra PATH'e bak.
    here = os.path.dirname(os.path.abspath(__file__))
    local = os.path.join(here, "stockfish")
    if os.path.isfile(local) and os.access(local, os.X_OK):
        return local
    found = shutil.which("stockfish")
    if found:
        return found
    return None

def print_board(board: "chess.Board"):
    print()
    ranks = range(7, -1, -1) if not board.turn == chess.BLACK else range(7, -1, -1)
    for rank in range(7, -1, -1):
        row = f"{rank + 1} "
        for file in range(8):
            square = chess.square(file, rank)
            piece = board.piece_at(square)
            symbol = UNICODE_PIECES[piece.symbol()] if piece else "."
            row += symbol + " "
        print(row)
    print("  a b c d e f g h")
    print()

def choose_side():
    while True:
        ans = input("Beyaz mi oynamak istiyorsun, siyah mi? (b/s): ").strip().lower()
        if ans in ("b", "beyaz", "w", "white"):
            return chess.WHITE
        if ans in ("s", "siyah", "black"):
            return chess.BLACK
        print("Lutfen 'b' veya 's' yaz.")

def get_human_move(board: "chess.Board") -> "chess.Move":
    while True:
        move_str = input("Hamleni yaz (orn: e2e4, veya 'cikis'): ").strip().lower()
        if move_str in ("cikis", "exit", "quit"):
            print("Oyundan cikildi.")
            sys.exit(0)
        try:
            move = chess.Move.from_uci(move_str)
        except ValueError:
            print("Gecersiz format. Ornek: e2e4, g1f3, e7e8q (terfi icin).")
            continue
        if move in board.legal_moves:
            return move
        print("Bu hamle kurallara uygun degil, tekrar dene.")

def play_vs_pc(level: int):
    sf_path = find_stockfish()
    board = chess.Board()
    engine = None
    if sf_path:
        try:
            engine = chess.engine.SimpleEngine.popen_uci(sf_path)
            engine.configure({"Skill Level": max(0, min(20, level))})
            print(f"Stockfish bulundu ve basladi (seviye {level}). Yol: {sf_path}")
        except Exception as e:
            print(f"Stockfish baslatilamadi ({e}), basit yapay zekaya geciliyor.")
            engine = None
    else:
        print("Stockfish bulunamadi, basit (rastgele) bilgisayar hamlesi kullanilacak.")

    human_color = choose_side()
    print_board(board)

    import random
    while not board.is_game_over():
        if board.turn == human_color:
            move = get_human_move(board)
        else:
            if engine:
                result = engine.play(board, chess.engine.Limit(time=0.5))
                move = result.move
            else:
                move = random.choice(list(board.legal_moves))
            print(f"Bilgisayar oynadi: {move.uci()}")
        board.push(move)
        print_board(board)

    print("Oyun bitti:", board.result())
    print(board.outcome())
    if engine:
        engine.quit()

def play_pvp():
    board = chess.Board()
    print_board(board)
    while not board.is_game_over():
        side = "Beyaz" if board.turn == chess.WHITE else "Siyah"
        print(f"Sira: {side}")
        move = get_human_move(board)
        board.push(move)
        print_board(board)
    print("Oyun bitti:", board.result())

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--level", type=int, default=5, help="Stockfish zorluk seviyesi 0-20")
    parser.add_argument("--pvp", action="store_true", help="Iki oyuncu modu")
    args = parser.parse_args()

    print("=== Terminal Satranc ===")
    if args.pvp:
        play_pvp()
    else:
        play_vs_pc(args.level)

if __name__ == "__main__":
    main()
