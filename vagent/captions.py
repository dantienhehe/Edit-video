"""Captions: build timed cues (Whisper word timestamps, or text-proportional fallback),
write styled .ass + .srt, burn into video with the Vietnamese font."""
from __future__ import annotations

import re
from pathlib import Path

from .common import FONTS, ffmpeg

MAX_WORDS = 8


def chunk_text(text: str, max_words: int = MAX_WORDS) -> list[str]:
    parts = re.split(r"(?<=[.!?;:,…])\s+", text.strip())
    out: list[str] = []
    for p in parts:
        words = p.split()
        while len(words) > max_words:
            out.append(" ".join(words[:max_words]))
            words = words[max_words:]
        if words:
            out.append(" ".join(words))
    # merge fragments shorter than 4 words into the next chunk (e.g. "Thứ hai,")
    merged: list[str] = []
    for c in out:
        if merged and len(merged[-1].split()) < 4 and len(merged[-1].split()) + len(c.split()) <= max_words + 3:
            merged[-1] = merged[-1] + " " + c
        else:
            merged.append(c)
    return merged


def proportional_cues(text: str, start: float, end: float) -> list[tuple[float, float, str]]:
    """Spread chunks across [start, end] by character count (offline fallback)."""
    chunks = chunk_text(text)
    total = sum(len(c) for c in chunks) or 1
    t, cues = start, []
    for c in chunks:
        d = (end - start) * len(c) / total
        cues.append((t, t + d, c))
        t += d
    return cues


def whisper_cues(audio: Path, offset: float = 0.0, lang: str = "vi", model: str = "small") -> list[tuple[float, float, str]]:
    from faster_whisper import WhisperModel  # type: ignore

    m = WhisperModel(model, device="auto", compute_type="int8")
    segs, _ = m.transcribe(str(audio), language=lang, word_timestamps=True, vad_filter=True)
    cues, buf = [], []
    for s in segs:
        for w in s.words or []:
            buf.append(w)
            if len(buf) >= MAX_WORDS or w.word.strip()[-1:] in ".!?,;:":
                cues.append((buf[0].start + offset, buf[-1].end + offset, "".join(x.word for x in buf).strip()))
                buf = []
    if buf:
        cues.append((buf[0].start + offset, buf[-1].end + offset, "".join(x.word for x in buf).strip()))
    return cues


def _ts_ass(t: float) -> str:
    h, rem = divmod(max(t, 0), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _ts_srt(t: float) -> str:
    ms = int(round(max(t, 0) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


STYLES = {
    # name: (fontsize factor of height, primary, outline, back, bold, alignment, marginV factor)
    "clean": ("&H00FFFFFF", "&H00101010", "&H80000000", 0.052, 3, 2, 0.07),
    "box": ("&H00FFFFFF", "&H00000000", "&H90000000", 0.05, 3, 2, 0.07),   # semi-transparent box
    "tiktok": ("&H00FFFFFF", "&H00000000", "&H00000000", 0.055, 5, 5, 0.30),  # big, centre-low, thick outline
}


def write_ass(cues, path: Path, w: int, h: int, style: str = "clean", highlight: str = "&H0000D7FF") -> Path:
    prim, outl, back, fs, ol, align, mv = STYLES.get(style, STYLES["clean"])
    border_style = 3 if style == "box" else 1
    size = int(h * fs) if w >= h else int(w * fs * 1.25)
    margin_v = int(h * mv) if style != "tiktok" else int(h * 0.22)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Be Vietnam Pro,{size},{prim},{highlight},{outl},{back},-1,0,0,0,100,100,0,0,{border_style},{ol},1,{2 if style != 'tiktok' else 2},{int(w*0.08)},{int(w*0.08)},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [head]
    for a, b, t in cues:
        txt = t.upper() if style == "tiktok" else t
        lines.append(f"Dialogue: 0,{_ts_ass(a)},{_ts_ass(b)},Default,,0,0,0,,{txt}\n")
    path.write_text("".join(lines), encoding="utf-8")
    return path


def write_srt(cues, path: Path) -> Path:
    body = "".join(f"{i}\n{_ts_srt(a)} --> {_ts_srt(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(cues, 1))
    path.write_text(body, encoding="utf-8")
    return path


def burn(video: Path, ass: Path, out: Path) -> Path:
    esc = str(ass).replace("\\", "/").replace(":", r"\:")
    fdir = str(FONTS).replace(":", r"\:")
    ffmpeg("-i", str(video), "-vf", f"subtitles='{esc}':fontsdir='{fdir}'",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", str(out))
    return out
