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


ASR_DIR = Path(__file__).resolve().parent.parent / "models" / "asr-vi-zipformer"
_ASR = None


def _norm(w: str) -> str:
    return re.sub(r"[^\wÀ-ỹ]", "", w.lower())


def asr_word_times(audio: Path) -> list[tuple[str, float]]:
    """Offline Vietnamese ASR (sherpa-onnx zipformer) -> [(word, start_sec)]."""
    global _ASR
    import sherpa_onnx  # type: ignore
    import soundfile as sf  # type: ignore
    import subprocess
    import tempfile

    if _ASR is None:
        g = lambda p: str(next(ASR_DIR.glob(f"{p}*.onnx")))  # noqa: E731
        _ASR = sherpa_onnx.OfflineRecognizer.from_transducer(encoder=g("encoder"), decoder=g("decoder"), joiner=g("joiner"),
                                                             tokens=str(ASR_DIR / "tokens.txt"), num_threads=2)
    with tempfile.NamedTemporaryFile(suffix=".wav") as t:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(audio), "-ar", "16000", "-ac", "1", t.name], check=True)
        a, sr = sf.read(t.name, dtype="float32")
    s = _ASR.create_stream()
    s.accept_waveform(sr, a)
    _ASR.decode_stream(s)
    words: list[tuple[str, float]] = []
    for tok, ts in zip(s.result.tokens, s.result.timestamps):
        if tok.startswith((" ", "▁")) or not words:
            words.append((tok.strip(" ▁"), ts))
        else:
            words[-1] = (words[-1][0] + tok, words[-1][1])
    return words


def aligned_cues(text: str, audio: Path, offset: float, speech_end: float) -> list[tuple[float, float, str]]:
    """Time the ORIGINAL narration words with ASR timestamps (keeps spelling, punctuation, brand names)."""
    import difflib

    orig = text.split()
    asr = asr_word_times(audio)
    a_norm = [_norm(w) for w, _ in asr]
    o_norm = [_norm(w) for w in orig]
    times: list[float | None] = [None] * len(orig)
    for blk in difflib.SequenceMatcher(None, o_norm, a_norm, autojunk=False).get_opcodes():
        tag, i1, i2, j1, j2 = blk
        if tag in ("equal", "replace") and j2 > j1:
            for k, i in enumerate(range(i1, i2)):
                j = j1 + min(k * (j2 - j1) // max(i2 - i1, 1), j2 - j1 - 1)
                times[i] = asr[j][1]
    # fill gaps by interpolation
    known = [(i, t) for i, t in enumerate(times) if t is not None]
    if not known:
        return proportional_cues(text, offset, offset + speech_end)
    for i in range(len(times)):
        if times[i] is None:
            prev = max(((k, t) for k, t in known if k < i), default=(0, 0.0))
            nxt = min(((k, t) for k, t in known if k > i), default=(len(orig), speech_end))
            times[i] = prev[1] + (nxt[1] - prev[1]) * (i - prev[0]) / max(nxt[0] - prev[0], 1)
    # monotonic
    for i in range(1, len(times)):
        times[i] = max(times[i], times[i - 1])
    cues, start = [], 0
    for i, w in enumerate(orig):
        n = i - start + 1
        nxt_end = next((k for k in range(i + 1, min(i + 4, len(orig))) if orig[k][-1:] in ".!?;:…,"), None)
        orphan = nxt_end is not None and nxt_end - i <= 2  # would leave 1-2 words alone before punctuation
        if (n >= MAX_WORDS and not orphan) or n >= MAX_WORDS + 3 or w[-1:] in ".!?…" or (w[-1:] in ",;:" and n >= 4) or i == len(orig) - 1:
            t0 = times[start] + offset
            t1 = (times[i + 1] if i + 1 < len(orig) else speech_end) + offset
            cues.append((t0, max(t1 - 0.05, t0 + 0.4), " ".join(orig[start:i + 1])))
            start = i + 1
    for k in range(1, len(cues)):  # never overlap
        a0, a1, at = cues[k - 1]
        if a1 > cues[k][0] - 0.02:
            cues[k - 1] = (a0, max(a0 + 0.2, cues[k][0] - 0.02), at)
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


def ass_color(hex_color: str, alpha: int = 0) -> str:
    h = hex_color.lstrip("#")
    return f"&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def write_ass(cues, path: Path, w: int, h: int, style: str = "clean", font: str = "Be Vietnam Pro",
              colors: dict | None = None) -> Path:
    """styles: clean (outline), box (solid box), tiktok (big uppercase, centre-low), brand (white on brand box)."""
    col = {"primary": "#FFFFFF", "outline": "#101010", "box": "#000000", "highlight": "#FFD700", **(colors or {})}
    fs, ol, align, mv = {"clean": (0.05, 3, 2, 0.04), "box": (0.048, 3, 2, 0.04), "brand": (0.046, 4, 2, 0.035),
                         "tiktok": (0.055, 5, 2, 0.22)}.get(style, (0.052, 3, 2, 0.07))
    border_style = 3 if style in ("box", "brand") else 1
    prim = ass_color(col["primary"])
    if style == "box":
        outl, back = ass_color("#000000", 0x60), ass_color("#000000", 0x60)
    elif style == "brand":
        outl, back = ass_color(col["box"]), ass_color(col["box"])
    else:
        outl, back = ass_color(col["outline"]), ass_color("#000000", 0x80)
    size = int(h * fs) if w >= h else int(w * fs * 1.25)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{size},{prim},{ass_color(col['highlight'])},{outl},{back},-1,0,0,0,100,100,0,0,{border_style},{ol},0,{align},{int(w*0.08)},{int(w*0.08)},{int(h*mv)},1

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


def burn(video: Path, ass: Path | None, out: Path, fonts_dirs: list[Path] | None = None,
         logo: Path | None = None, logo_pos: str = "tr", logo_ratio: float = 0.09, logo_opacity: float = 0.9) -> Path:
    """Burn subtitles and/or a corner logo in one encode."""
    import shutil
    import tempfile
    from .common import probe_duration  # noqa: F401

    fdir = Path(tempfile.mkdtemp())
    for d in [FONTS, *(fonts_dirs or [])]:
        for f in Path(d).glob("*.ttf"):
            shutil.copy(f, fdir / f.name)
    chain = "[0:v]null[v0]"
    inputs = ["-i", str(video)]
    if logo:
        inputs += ["-i", str(logo)]
        pos = {"tr": "W-w-W*0.025:H*0.035", "tl": "W*0.025:H*0.035", "br": "W-w-W*0.025:H-h-H*0.035", "bl": "W*0.025:H-h-H*0.035"}[logo_pos]
        import json as _j
        from .common import run as _run
        st = _j.loads(_run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "json", str(video)]).stdout)["streams"][0]
        lw = int(min(st["width"], st["height"]) * logo_ratio * 1.25) // 2 * 2
        chain = f"[1:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa={logo_opacity}[lg];[0:v][lg]overlay={pos}[v0]"
    if ass:
        esc = str(ass).replace("\\", "/").replace(":", r"\:")
        chain += f";[v0]subtitles='{esc}':fontsdir='{fdir}'[v]"
    else:
        chain += ";[v0]null[v]"
    ffmpeg(*inputs, "-filter_complex", chain, "-map", "[v]", "-map", "0:a?",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", str(out))
    return out
