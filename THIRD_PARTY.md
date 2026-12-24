# Third-party components

These parts were made by others and keep their own licenses.

| Component | Where | License | Source |
|---|---|---|---|
| Stockfish 10, compiled to WebAssembly and JavaScript (stockfish.js 10.0.2) | `web/vendor/stockfish.js/`, embedded in `index.html` | GPL v3, [text](licenses/GPL-3.0.txt) | https://github.com/niklasf/stockfish.js |
| "Cburnett" chess pieces by Colin M. L. Burnett, the Classic theme | `desktop/pieces/`, embedded in `index.html` | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/Category:SVG_chess_pieces |
| Marcellus font by Brian J. Bonislawsky (Astigmatic) | `web/vendor/marcellus/`, embedded in `index.html` | SIL Open Font License 1.1 | https://fontsource.org/fonts/marcellus |

`web/build.py` makes one change to the Stockfish loader while embedding it: the engine's binary is passed in memory instead of being downloaded.

The desktop version also uses these programs, which are installed separately and are not included here: Stockfish, pygame, python-chess, edge-tts, espeak-ng and ffmpeg.
