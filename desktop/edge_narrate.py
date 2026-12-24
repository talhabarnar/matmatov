#!/usr/bin/env python3
"""
edge_narrate.py — small helper for English narration using edge-tts
(Microsoft Edge's free neural TTS), with the same post-processing chain
that was tuned by ear for the chess project's mate-clip commentary
(highpass 90Hz, presence boost @2800Hz, +4dB gain, limiter @0.9 ceiling;
no noise-reduction/dynaudnorm — that caused warbling before).

Requires:
    pip3 install edge-tts
    ffmpeg (already on this machine)

CLI usage:
    python3 edge_narrate.py "White plays Queen takes Rook, checkmate." out.mp3
    python3 edge_narrate.py "text" out.mp3 en-US-GuyNeural
    python3 edge_narrate.py --batch clips.json  (see batch format below)

Library usage:
    import asyncio
    from edge_narrate import narrate
    asyncio.run(narrate("Checkmate!", "mate.mp3"))

Good English voice choices for commentary/dramatic lines:
    en-US-GuyNeural          - deep, clear male, good default for mate commentary
    en-US-ChristopherNeural  - calm, authoritative male
    en-GB-RyanNeural         - British male, crisp
    en-US-AriaNeural         - clear female, good general narrator
    en-US-JennyNeural        - warm female

List all available voices any time with:
    python3 -m edge_tts --list-voices
"""
import asyncio
import json
import os
import subprocess
import sys

DEFAULT_VOICE = "en-US-GuyNeural"


async def _tts_raw(text: str, raw_path: str, voice: str = DEFAULT_VOICE,
                    rate: str = "+0%", pitch: str = "+0Hz") -> None:
    import edge_tts
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    await communicate.save(raw_path)


def _polish(raw_path: str, out_path: str) -> None:
    """Apply the tuned audio chain: highpass -> presence EQ -> gain -> limiter."""
    filt = (
        "highpass=f=90,"
        "equalizer=f=2800:width_type=q:w=1:g=4,"
        "volume=4dB,"
        "alimiter=limit=0.9:level=disabled"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", raw_path, "-af", filt, "-codec:a", "libmp3lame",
         "-qscale:a", "2", out_path],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


async def narrate(text: str, out_path: str, voice: str = DEFAULT_VOICE,
                   rate: str = "+0%", pitch: str = "+0Hz", polish: bool = True) -> str:
    """Generate one narration line. Returns the final file path."""
    if not polish:
        await _tts_raw(text, out_path, voice, rate, pitch)
        return out_path
    raw_path = out_path + ".raw.mp3"
    await _tts_raw(text, raw_path, voice, rate, pitch)
    _polish(raw_path, out_path)
    os.remove(raw_path)
    return out_path


async def _batch(spec_path: str) -> None:
    """
    clips.json format:
    {
      "voice": "en-US-GuyNeural",
      "out_dir": "narration_en",
      "clips": {
        "mate_01": "White plays Queen takes Rook, checkmate.",
        "mate_02": "A classic smothered mate."
      }
    }
    """
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    voice = spec.get("voice", DEFAULT_VOICE)
    out_dir = spec.get("out_dir", "narration_en")
    os.makedirs(out_dir, exist_ok=True)
    for key, text in spec["clips"].items():
        out_path = os.path.join(out_dir, f"{key}.mp3")
        print("Generating:", out_path)
        await narrate(text, out_path, voice=voice)


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if args[0] == "--batch":
        asyncio.run(_batch(args[1]))
        return
    text = args[0]
    out_path = args[1] if len(args) > 1 else "narration.mp3"
    voice = args[2] if len(args) > 2 else DEFAULT_VOICE
    asyncio.run(narrate(text, out_path, voice=voice))
    print("Saved:", out_path)


if __name__ == "__main__":
    main()
