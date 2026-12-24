# Matmatov

A chess game with a 3D board, a talking coach and a trainer full of famous checkmates. It runs in the browser from one file, with nothing to install.

![The Neon Night theme](docs/neon.jpg)

| Royal Teal | Classic Wood | Crimson Court |
|---|---|---|
| ![](docs/teal.jpg) | ![](docs/wood.jpg) | ![](docs/crimson.jpg) |

## Play

**[Play in your browser](https://talhabarnar.github.io/matmatov/)**

Or download [`index.html`](index.html) and open it in Chrome, Edge, Safari or Firefox. It works offline.

## What it does

- **Play Stockfish** on ten levels, from Beginner to Epic, or play a friend on the same screen.
- **Level up.** Every game earns points, and level 100 unlocks Hardcore AI.
- **Coach.** It judges each move, names a better one after a mistake, warns about threats, and sums up the game. Short, Normal or Detailed, spoken or text only.
- **Learn.** 22 famous games and mating patterns that play themselves, from Fool's Mate to Kasparov's Immortal.
- **Boards.** Four themes in 3D and 2D, plus a classic flat set.

| Key | Action |
|---|---|
| `B` | 3D or 2D board |
| `T` | next theme |
| `R` | new game |
| `M` | menu |
| `←` `→` `Space` | step through or pause a famous game |

## Desktop version (Python)

The original app, with a newer Stockfish and neural voices:

```
brew install stockfish ffmpeg          # Linux: sudo apt install stockfish ffmpeg
cd desktop
pip3 install -r requirements.txt
python3 chess_gui.py
```

The voices come from Microsoft Edge's online service. Without internet the coach uses espeak-ng. `python3 coach.py --check` tests both. This version has been used on macOS; it is untested on Windows.

## Folders

| Folder | Contents |
|---|---|
| `index.html` | the finished web game (built file) |
| `web/` | its source: rules, coach, board, engine, voice, screens |
| `desktop/` | the Python version |
| `art/` | Blender scripts that modelled and rendered the board and pieces |

To rebuild the web game after a change: `pip install pillow && python3 web/build.py`

## License

Matmatov is © 2026 Talha Barnar, all rights reserved. You may play it for free; see [LICENSE](LICENSE). Stockfish, the classic piece set and the title font have their own open licenses, listed in [THIRD_PARTY.md](THIRD_PARTY.md).

---

**Türkçe:** Matmatov, tarayıcıda çalışan bir satranç oyunudur. [Buradan oyna](https://talhabarnar.github.io/matmatov/), kurulum gerekmez.
