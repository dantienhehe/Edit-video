"""Lời nói -> danh sách từ có thời gian bắt đầu/kết thúc (ASR tiếng Việt offline) + sửa tên riêng.

ASR (sherpa-onnx zipformer) chỉ cho thời điểm bắt đầu từng từ; điểm kết thúc lấy từ năng lượng âm thanh
(từ kết thúc khi tiếng nói tắt trước từ kế tiếp). Tên riêng tiếng Anh (UniTutor, ACCA, Big4, inbox…) ASR
không có trong từ vựng nên hay nghe nhầm → sửa bằng từ điển cụm từ: `asr_fix.yaml` (chung) + `asr_fix:` trong brand.yaml.
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).parent
FIX_FILE = HERE / "asr_fix.yaml"


def norm(w: str) -> str:
    """so khớp không dấu, không hoa/thường, bỏ dấu câu."""
    w = unicodedata.normalize("NFD", w.lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9/]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def load_audio(path: Path, sr: int = 16000) -> np.ndarray:
    import soundfile as sf  # type: ignore
    with tempfile.NamedTemporaryFile(suffix=".wav") as t:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(path), "-vn", "-ar", str(sr), "-ac", "1", t.name], check=True)
        a, _ = sf.read(t.name, dtype="float32")
    return a


def _envelope(a: np.ndarray, sr: int = 16000, hop: float = 0.01) -> tuple[np.ndarray, float]:
    n = int(sr * hop)
    k = len(a) // n
    rms = np.sqrt((a[: k * n].reshape(k, n) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    # ngưỡng tiếng nói: giữa nền ồn (phân vị 10) và tiếng nói (phân vị 90)
    lo, hi = np.percentile(db, 10), np.percentile(db, 90)
    thr = lo + 0.35 * (hi - lo)
    return db > thr, hop


def asr_chunked(a: np.ndarray, sr: int = 16000, max_len: float = 8.0) -> list[tuple[str, float]]:
    """ASR theo cụm ngắn (cắt ở chỗ lặng/trũng năng lượng). sherpa chạy trên cả file dài bị trôi mốc ~1 s sau vài chục giây
    → điểm cắt lệch, dính cả tiếng thừa đứng trước câu (đo 04/12/2026, MNS-003). Cụm ≤ 8 s thì mốc đúng ±40 ms."""
    import soundfile as sf  # type: ignore
    from .. import captions
    hop = int(sr * 0.01); k = len(a) // hop
    if k == 0: return []
    db = 20 * np.log10(np.sqrt((a[: k * hop].reshape(k, hop) ** 2).mean(1) + 1e-12) + 1e-9)
    lo, hi = np.percentile(db, 10), np.percentile(db, 95)
    v = db > lo + 0.45 * (hi - lo)
    isl, i = [], 0
    while i < k:
        if v[i]:
            j = i
            while j < k and v[j]: j += 1
            if isl and i - isl[-1][1] < 15: isl[-1][1] = j
            else: isl.append([i, j])
            i = j
        else: i += 1
    isl = [x for x in isl if x[1] - x[0] >= 8]
    lim = int(max_len * 100); chunks = []
    for s, e in isl:
        while e - s > lim:
            w = db[s + lim // 2: s + lim]
            c = s + lim // 2 + int(np.argmin(np.convolve(w, np.ones(9) / 9, "same")))
            chunks.append((s, c)); s = c
        chunks.append((s, e))
    out, pad = [], 0.4
    for s, e in chunks:
        t0 = max(0.0, s / 100 - 0.1); t1 = e / 100 + 0.12
        seg = np.concatenate([np.zeros(int(pad * sr), np.float32), a[int(t0 * sr):int(t1 * sr)].astype(np.float32),
                              np.zeros(int(pad * sr), np.float32)])
        with tempfile.NamedTemporaryFile(suffix=".wav") as t:
            sf.write(t.name, seg, sr)
            for w, ts in captions.asr_word_times(Path(t.name)):
                tt = max(t0, t0 + ts - pad)
                if not out or tt > out[-1][1] + 0.02: out.append((w, tt))
    return out


def transcribe(path: Path) -> list[dict]:
    """-> [{w, t0, t1}] theo giây của file nguồn."""
    a = load_audio(path)
    raw = asr_chunked(a)
    voiced, hop = _envelope(a)
    dur = len(a) / 16000
    out = []
    for i, (w, t) in enumerate(raw):
        nxt = raw[i + 1][1] if i + 1 < len(raw) else dur
        # ASR hay đặt mốc sớm/trễ ~40 ms; điểm cuối = khung có tiếng cuối cùng trước từ kế
        j0, j1 = int(t / hop), max(int(nxt / hop), int(t / hop) + 1)
        seg = voiced[j0:j1]
        if seg.any():
            last = j0 + int(np.nonzero(seg)[0][-1]) + 1
            t1 = min(nxt, max(t + 0.12, last * hop + 0.03))
        else:
            t1 = min(nxt, t + 0.25)
        out.append({"w": w.lower(), "t0": round(float(t), 3), "t1": round(float(t1), 3)})
    return out


def load_fixes(brand=None, extra: dict | None = None) -> list[tuple[list[str], str]]:
    d: dict = {}
    if FIX_FILE.exists():
        d.update(yaml.safe_load(FIX_FILE.read_text(encoding="utf-8")) or {})
    if brand is not None:
        d.update(brand.data.get("asr_fix", {}) or {})
    d.update(extra or {})
    fixes = [([norm(x) for x in k.split()], v) for k, v in d.items()]
    return sorted(fixes, key=lambda f: -len(f[0]))  # cụm dài trước


def apply_fixes(words: list[dict], fixes) -> list[dict]:
    """Thay cụm ASR nghe nhầm bằng tên đúng, giữ mốc t0 của từ đầu, t1 của từ cuối."""
    out, i = [], 0
    nw = [norm(w["w"]) for w in words]
    while i < len(words):
        for pat, rep in fixes:
            n = len(pat)
            if n and nw[i:i + n] == pat:
                rw = str(rep).split()
                if len(rw) == n:  # cùng số từ → giữ mốc từng từ
                    out += [{"w": r, "t0": words[i + k]["t0"], "t1": words[i + k]["t1"],
                             **({"fix": True} if norm(r) != nw[i + k] else {})} for k, r in enumerate(rw)]
                else:  # chia đều thời gian cụm cho các từ mới
                    a, b = words[i]["t0"], words[i + n - 1]["t1"]; step = (b - a) / len(rw)
                    out += [{"w": r, "t0": round(a + k * step, 3), "t1": round(a + (k + 1) * step, 3), "fix": True} for k, r in enumerate(rw)]
                i += n
                break
        else:
            out.append(dict(words[i])); i += 1
    return out


def sentences(words: list[dict], gap: float = 0.45) -> list[list[int]]:
    """chia câu theo khoảng nghỉ (chỉ số từ)."""
    out, cur = [], []
    for i, w in enumerate(words):
        if cur and w["t0"] - words[cur[-1]]["t1"] > gap:
            out.append(cur); cur = []
        cur.append(i)
    if cur: out.append(cur)
    return out


def pretty(words: list[dict], gap: float = 0.45) -> str:
    """bản đọc cho người/Claude: mỗi câu 1 dòng kèm mốc giây."""
    lines = []
    for s in sentences(words, gap):
        a, b = words[s[0]], words[s[-1]]
        lines.append(f"[{a['t0']:7.2f}–{b['t1']:7.2f}] " + " ".join(words[i]["w"] for i in s))
    return "\n".join(lines)


def get(path: Path, cache_dir: Path, brand=None, extra_fix: dict | None = None) -> list[dict]:
    """transcribe có cache (theo tên + kích thước + mtime file), rồi sửa tên riêng."""
    st = path.stat()
    cache_dir.mkdir(parents=True, exist_ok=True)
    f = cache_dir / f"{path.stem}.{st.st_size}.{int(st.st_mtime)}.words.json"
    if f.exists():
        raw = json.loads(f.read_text(encoding="utf-8"))
    else:
        raw = transcribe(path)
        f.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    return apply_fixes(raw, load_fixes(brand, extra_fix))
