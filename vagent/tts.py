"""Text-to-speech with automatic fallback.

Engines (best first, Vietnamese):
  gemini  - Google Gemini TTS (GEMINI_API_KEY). Natural, style-controllable by prompt (voice.style), voices: Kore, Aoede,
            Leda, Zephyr (nữ) · Charon, Puck, Orus, Fenrir (nam) … model in voice.gemini_model
  edge    - Microsoft Edge neural voices, free, needs internet. vi-VN-HoaiMyNeural (nữ), vi-VN-NamMinhNeural (nam)
  fpt     - FPT.AI TTS v5 (FPT_API_KEY). Giọng: banmai, thuminh, myan, lannhi (nữ), leminh, giahuy, minhquang (nam)
  eleven  - ElevenLabs multilingual v2 (ELEVENLABS_API_KEY, voice id in voice.name) — có thể clone giọng giảng viên
  openai  - OpenAI TTS (OPENAI_API_KEY)
  piper   - offline neural Vietnamese (models/piper-vi-vais1000, run setup/download_models.sh) — good drafts & no-internet
  gtts    - Google Translate TTS, needs internet
  espeak  - offline robotic, last resort
  file    - your own recorded voice (scene.audio or voice.path)

Brand names are read with `pronunciations` from the brand kit (e.g. UniTutor -> "Diu ni Tiu tơ") — captions keep the real spelling.
"""
from __future__ import annotations

import asyncio
import os
import re
import subprocess
import time
from pathlib import Path

from .common import ROOT, ffmpeg, which

DEFAULT_VOICE = {"engine": "edge", "name": "vi-VN-HoaiMyNeural", "rate": "+0%", "pitch": "+0Hz", "lang": "vi"}
PIPER_DIR = ROOT / "models" / "piper-vi-vais1000"


def apply_pronunciations(text: str, pron: dict | None) -> str:
    for word, say in (pron or {}).items():
        text = re.sub(rf"\b{re.escape(word)}\b", say, text, flags=re.IGNORECASE)
    return text


def _to_wav(src: Path, dst: Path, speed: float = 1.0) -> None:
    af = ["-af", f"atempo={speed}"] if abs(speed - 1) > 0.01 else []
    ffmpeg("-i", str(src), *af, "-ar", "48000", "-ac", "2", str(dst))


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


def _gemini(text: str, out: Path, v: dict) -> None:
    """Gemini TTS via REST generateContent → 24 kHz 16-bit mono PCM."""
    import base64
    import requests  # type: ignore

    model = v.get("gemini_model") or os.environ.get("VAGENT_GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
    style = v.get("style", "Đọc bằng tiếng Việt chuẩn giọng miền Bắc, như một giảng viên trẻ thân thiện, rõ ràng, nhịp vừa phải")
    verbatim = not model.startswith("gemini-2.")  # Gemini 3.x TTS reads the text verbatim: style goes in the system instruction
    body = {
        "contents": [{"parts": [{"text": text, "speech_metadata": {"style": style}} if verbatim else {"text": f"{style}: {text}"}]}],
        "generationConfig": {"responseModalities": ["AUDIO"],
                             "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v.get("gemini_voice", "Kore")}}}},
    }
    keys = [k.strip() for k in os.environ.get("GEMINI_API_KEYS", "").split(",") if k.strip()] or [os.environ["GEMINI_API_KEY"]]
    for i, key in enumerate(keys):  # next key when one hits its quota (429)
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                          headers={"x-goog-api-key": key}, json=body, timeout=180)
        if r.status_code != 429 or i == len(keys) - 1:
            break
    r.raise_for_status()
    part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
    data = base64.b64decode(part["data"])
    if data[:4] == b"RIFF":  # Gemini 3.x returns WAV by default
        wav = out.with_suffix(".src.wav"); wav.write_bytes(data)
        return _to_wav(wav, out)
    pcm = out.with_suffix(".pcm")
    pcm.write_bytes(data)
    rate = 24000
    mt = part.get("mimeType", "")
    if "rate=" in mt:
        rate = int(mt.split("rate=")[1].split(";")[0])
    ffmpeg("-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", str(pcm), "-ar", "48000", "-ac", "2", str(out))


def _chirp(text: str, out: Path, v: dict) -> None:
    """Google Cloud TTS Chirp 3: HD (vi-VN), API key auth. ~1M ký tự/tháng miễn phí, sau đó $30/1M."""
    import base64
    import requests  # type: ignore

    name = v.get("chirp_voice", "vi-VN-Chirp3-HD-Aoede")
    body = {"input": {"text": text}, "voice": {"languageCode": name[:5], "name": name},
            "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 48000, "speakingRate": float(v.get("chirp_rate", 1.0))}}
    key = os.environ.get("GOOGLE_TTS_API_KEY") or os.environ["GEMINI_API_KEY"]
    r = requests.post("https://texttospeech.googleapis.com/v1/text:synthesize", params={"key": key}, json=body, timeout=180)
    r.raise_for_status()
    raw = out.with_suffix(".lin.wav")
    raw.write_bytes(base64.b64decode(r.json()["audioContent"]))
    _to_wav(raw, out)


def _fpt(text: str, out: Path, v: dict) -> None:
    import requests  # type: ignore

    r = requests.post("https://api.fpt.ai/hmi/tts/v5", data=text.encode("utf-8"), timeout=60,
                      headers={"api-key": os.environ["FPT_API_KEY"], "voice": v.get("fpt_voice", "banmai"),
                               "speed": str(v.get("fpt_speed", 0)), "format": "mp3"})
    r.raise_for_status()
    url = r.json()["async"]
    mp3 = out.with_suffix(".mp3")
    for _ in range(40):  # file is produced asynchronously
        time.sleep(1.5)
        g = requests.get(url, timeout=60)
        if g.status_code == 200 and len(g.content) > 1000:
            mp3.write_bytes(g.content)
            return _to_wav(mp3, out)
    raise RuntimeError("FPT.AI audio not ready in time")


def _openai(text: str, out: Path, v: dict) -> None:
    from openai import OpenAI  # type: ignore

    mp3 = out.with_suffix(".mp3")
    with OpenAI().audio.speech.with_streaming_response.create(
        model=v.get("model", "gpt-4o-mini-tts"), voice=v.get("openai_voice", "alloy"), input=text,
        instructions=v.get("instructions", "Giọng giảng viên trẻ, thân thiện, rõ ràng, tốc độ vừa phải."),
    ) as r:
        r.stream_to_file(mp3)
    _to_wav(mp3, out)


def _eleven(text: str, out: Path, v: dict) -> None:
    import requests  # type: ignore

    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{v['eleven_voice']}",
                      headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}, timeout=120,
                      json={"text": text, "model_id": v.get("eleven_model", "eleven_multilingual_v2"),
                            "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.2}})
    r.raise_for_status()
    mp3 = out.with_suffix(".mp3")
    mp3.write_bytes(r.content)
    _to_wav(mp3, out)


def _piper(text: str, out: Path, v: dict) -> None:
    model = next(PIPER_DIR.glob("*.onnx"))
    raw = out.with_suffix(".piper.wav")
    # length_scale < 1 = faster. Map edge-style rate "+10%" to piper length scale.
    rate = int(str(v.get("rate", "+0%")).strip("%+") or 0)
    ls = max(0.6, 1 - rate / 100)
    p = subprocess.run(["python3", "-m", "piper", "-m", str(model), "-c", str(model) + ".json", "-f", str(raw),
                        "--length-scale", f"{ls:.2f}", "--sentence-silence", "0.25"],
                       input=text, text=True, capture_output=True)
    if p.returncode != 0 or not raw.exists():
        raise RuntimeError(p.stderr[-300:])
    # light polish: de-ess, warmth, gentle compression
    ffmpeg("-i", str(raw), "-af", "highpass=f=70,equalizer=f=180:t=q:w=1:g=2,equalizer=f=6500:t=q:w=2:g=-3,"
           "acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120", "-ar", "48000", "-ac", "2", str(out))


def _gtts(text: str, out: Path, v: dict) -> None:
    from gtts import gTTS  # type: ignore

    mp3 = out.with_suffix(".mp3")
    gTTS(text, lang=v.get("lang", "vi")).save(str(mp3))
    _to_wav(mp3, out, speed=1.15)


def _espeak(text: str, out: Path, v: dict) -> None:
    raw = out.with_suffix(".raw.wav")
    subprocess.run(["espeak-ng", "-v", v.get("lang", "vi"), "-s", "150", "-w", str(raw), text], check=True)
    _to_wav(raw, out)


ENGINES = {"gemini": _gemini, "chirp": _chirp, "edge": _edge, "fpt": _fpt, "eleven": _eleven, "openai": _openai, "piper": _piper, "gtts": _gtts, "espeak": _espeak}
FALLBACK_ORDER = ["edge", "piper", "gtts", "espeak"]


NATURAL = {"gemini", "chirp", "eleven", "openai"}


def tighten(wav: Path, max_pause: float | None = None, speed: float = 1.0) -> None:
    """Rút mọi khoảng lặng dài hơn `max_pause` giây về đúng `max_pause`, rồi đổi tốc độ (giữ cao độ). Sửa tại chỗ.

    Học từ video mẫu 29/12/2026: giọng AI hay nghỉ 0,5–0,7 s sau mỗi câu, video kể chuyện nhịp nhanh chỉ để ~0,1–0,3 s.
    """
    import numpy as np
    import wave

    if max_pause:
        with wave.open(str(wav)) as w:
            par, sr, ch = w.getparams(), w.getframerate(), w.getnchannels()
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, ch)
        hop = sr // 100
        n = len(x) // hop
        rms = np.sqrt((x[: n * hop, 0].astype(np.float64).reshape(n, hop) ** 2).mean(1)) + 1e-3
        quiet = 20 * np.log10(rms) < 20 * np.log10(np.percentile(rms, 95)) - 32
        keep, i, half = [], 0, max(2, int(max_pause * 50))
        while i < n:
            j = i
            while j < n and quiet[j] == quiet[i]:
                j += 1
            if quiet[i] and j - i > 2 * half:
                keep += [(i, i + half), (j - half, j)]
            else:
                keep.append((i, j))
            i = j
        parts = [x[a * hop: b * hop].astype(np.float32).copy() for a, b in keep]
        fade = np.linspace(0, 1, hop // 2, dtype=np.float32)[:, None]
        for k in range(1, len(parts)):  # chống tiếng click ở chỗ nối
            if keep[k][0] != keep[k - 1][1]:
                parts[k - 1][-len(fade):] *= fade[::-1]
                parts[k][: len(fade)] *= fade
        with wave.open(str(wav), "wb") as w:
            w.setparams(par)
            w.writeframes(np.concatenate(parts).astype(np.int16).tobytes())
    if abs(speed - 1) > 0.01:
        tmp = wav.with_suffix(".speed.wav")
        _to_wav(wav, tmp, speed)
        tmp.replace(wav)


def synthesize(text: str, out: Path, voice: dict | None = None, pronunciations: dict | None = None) -> str:
    """Write 48 kHz stereo WAV to `out`. Returns the engine that succeeded."""
    v = {**DEFAULT_VOICE, **(voice or {})}
    if v["engine"] == "file":
        _to_wav(Path(v["path"]), out)
        return "file"
    spoken = apply_pronunciations(text, pronunciations)
    order = [v["engine"]] + [e for e in FALLBACK_ORDER if e != v["engine"]]
    if os.environ.get("VAGENT_TTS"):  # force an engine, e.g. VAGENT_TTS=piper for offline drafts
        order = [os.environ["VAGENT_TTS"]]
    errors = []
    for eng in order:
        if eng == "espeak" and not which("espeak-ng"):
            continue
        if eng == "piper" and not PIPER_DIR.exists():
            errors.append("piper: models/piper-vi-vais1000 missing (run setup/download_models.sh)")
            continue
        try:
            # LLM voices (gemini, chirp, eleven) đọc đúng tên riêng/tiếng Anh: không phiên âm kiểu "Diu ni rai"
            ENGINES[eng](text if eng in NATURAL and not v.get("pronounce") else spoken, out, v)
            if v.get("max_pause") or v.get("speed"):
                tighten(out, v.get("max_pause"), float(v.get("speed", 1.0)))
            return eng
        except Exception as e:  # noqa: BLE001
            errors.append(f"{eng}: {str(e)[:140]}")
    raise RuntimeError("All TTS engines failed:\n" + "\n".join(errors))
