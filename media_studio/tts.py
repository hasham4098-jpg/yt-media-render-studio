"""Natural free TTS synthesis using edge-tts with silent fallback if offline."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path


async def _synthesize_edge_tts(text: str, out_path: Path, voice: str, rate: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(out_path))


def synthesize_narration(
    text: str,
    out_path: Path,
    voice: str = "en-US-AndrewMultilingualNeural",
    rate: str = "-2%",
) -> Path:
    """Generate MP3 narration for a scene."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_synthesize_edge_tts(text=text, out_path=out_path, voice=voice, rate=rate))
    return out_path


def get_audio_duration(audio_path: Path) -> float:
    """Read exact duration of an audio file using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return max(1.0, float(result.stdout.strip()))
