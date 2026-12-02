"""Text-to-speech with automatic fallback.

Engines (best first):
  edge   - Microsoft Edge neural voices, free, needs internet. VN: vi-VN-HoaiMyNeural (nữ), vi-VN-NamMinhNeural (nam)
  openai - OpenAI TTS (needs OPENAI_API_KEY)
  eleven - ElevenLabs (needs ELEVENLABS_API_KEY, voice id in voice.name)
  gtts   - Google Translate TTS, free, needs internet
  espeak - offline, robotic; only for drafts / testing timing
  file   - use a recorded voice file you supply (voice.path or scene.audio)
"""
from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path

from .common import ffmpeg, which

DEFAULT_VOICE = {"engine": "edge", "name": "vi-VN-HoaiMyNeural", "rate": "+0%", "pitch": "+0Hz", "lang": "vi"}


def _to_wav(src: Path, dst: Path) -> None:
    ffmpeg("-i", str(src), "-ar", "48000", "-ac", "2", str(dst))


def _edge(text: str, out: Path, v: dict) -> None:
    import edge_tts  # type: ignore

    mp3 = out.with_suffix(".mp3")

    async def go():
        c = edge_tts.Communicate(text, v.get("name", DEFAULT_VOICE["name"]), rate=v.get("rate", "+0%"), pitch=v.get("pitch", "+0Hz"))
        await c.save(str(mp3))

    asyncio.run(go())
    if not mp3.exists() or mp3.stat().st_size == 0:
        raise RuntimeError("edge-tts produced no audio")
    _to_wav(mp3, out)


def _gtts(text: str, out: Path, v: dict) -> None:
    from gtts import gTTS  # type: ignore

    mp3 = out.with_suffix(".mp3")
    gTTS(text, lang=v.get("lang", "vi")).save(str(mp3))
    _to_wav(mp3, out)


def _openai(text: str, out: Path, v: dict) -> None:
    from openai import OpenAI  # type: ignore

    mp3 = out.with_suffix(".mp3")
    client = OpenAI()
    with client.audio.speech.with_streaming_response.create(
        model=v.get("model", "gpt-4o-mini-tts"), voice=v.get("name", "alloy"), input=text,
        instructions=v.get("instructions", "Giọng giảng viên thân thiện, rõ ràng, tốc độ vừa phải."),
    ) as r:
        r.stream_to_file(mp3)
    _to_wav(mp3, out)


def _eleven(text: str, out: Path, v: dict) -> None:
    import requests  # type: ignore

    key = os.environ["ELEVENLABS_API_KEY"]
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{v['name']}",
        headers={"xi-api-key": key}, timeout=120,
        json={"text": text, "model_id": v.get("model", "eleven_multilingual_v2")},
    )
    r.raise_for_status()
    mp3 = out.with_suffix(".mp3")
    mp3.write_bytes(r.content)
    _to_wav(mp3, out)


def _espeak(text: str, out: Path, v: dict) -> None:
    raw = out.with_suffix(".raw.wav")
    subprocess.run(["espeak-ng", "-v", v.get("lang", "vi"), "-s", "150", "-w", str(raw), text], check=True)
    _to_wav(raw, out)


ENGINES = {"edge": _edge, "openai": _openai, "eleven": _eleven, "gtts": _gtts, "espeak": _espeak}
FALLBACK_ORDER = ["edge", "gtts", "espeak"]


def synthesize(text: str, out: Path, voice: dict | None = None) -> str:
    """Write 48 kHz stereo WAV to `out`. Returns the engine that succeeded."""
    v = {**DEFAULT_VOICE, **(voice or {})}
    if v["engine"] == "file":
        _to_wav(Path(v["path"]), out)
        return "file"
    order = [v["engine"]] + [e for e in FALLBACK_ORDER if e != v["engine"]]
    if os.environ.get("VAGENT_TTS"):  # force engine, e.g. VAGENT_TTS=espeak for offline drafts
        order = [os.environ["VAGENT_TTS"]]
    errors = []
    for eng in order:
        if eng == "espeak" and not which("espeak-ng"):
            continue
        try:
            ENGINES[eng](text, out, v)
            return eng
        except Exception as e:  # noqa: BLE001
            errors.append(f"{eng}: {str(e)[:120]}")
    raise RuntimeError("All TTS engines failed:\n" + "\n".join(errors))
