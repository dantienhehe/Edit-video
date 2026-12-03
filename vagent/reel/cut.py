"""Tự cắt footage theo lời nói: bỏ khoảng lặng, từ đệm (ờ, ừm), đoạn nói lại (retake — giữ lần nói sau cùng).

Kết quả là EDL: danh sách đoạn nguồn [(a, b)] + từ đã đổi sang giờ output. Mỗi chỗ nối là một "jump cut";
engine che bằng cách đổi độ zoom xen kẽ (như đổi góc máy).
"""
from __future__ import annotations

import difflib

from .words import norm, sentences

FILLERS = {"ờ", "ừm", "ưm", "ơ", "hừm", "hmm", "ừmm", "ờm", "uhm", "um"}


def _sim(a: list[str], b: list[str]) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def find_retakes(words: list[dict], gap: float = 0.45, window: float = 20.0) -> set[int]:
    """Câu bị nói lại: câu sau bắt đầu giống câu trước (≥3 từ đầu trùng, hoặc giống ≥60%) → bỏ câu trước.
    Câu bị bỏ dở (≤3 từ) ngay trước một câu bắt đầu bằng cùng từ → cũng bỏ."""
    sents = sentences(words, gap)
    toks = [[norm(words[i]["w"]) for i in s] for s in sents]
    drop: set[int] = set()
    for i in range(len(sents)):
        for j in range(i + 1, len(sents)):
            if words[sents[j][0]]["t0"] - words[sents[i][-1]]["t1"] > window: break
            a, b = toks[i], toks[j]
            k = min(3, len(a))
            same_start = len(a) >= 1 and a[:k] == b[:k] and (k >= 3 or len(a) <= 3)
            if same_start or (len(a) >= 4 and _sim(a, b[: len(a) + 2]) >= 0.6):
                drop.update(sents[i])
                break
    return drop


def plan(words: list[dict], src_dur: float, silence: float = 0.35, pad_in: float = 0.08, pad_out: float = 0.14,
         fillers: bool = True, retakes: bool = True, keep: tuple[float, float] | None = None,
         min_range: float = 0.25) -> tuple[list[tuple[float, float]], list[dict], dict]:
    """-> (ranges nguồn, words theo giờ output [w,t0,t1,src_t0,hl?], thống kê)."""
    lo, hi = keep or (0.0, src_dur)
    idx = [i for i, w in enumerate(words) if w["t0"] >= lo - 0.05 and w["t1"] <= hi + 0.05]
    stats = {"fillers": 0, "retake_words": 0}
    if fillers:
        f = {i for i in idx if norm(words[i]["w"]) in {norm(x) for x in FILLERS}}
        stats["fillers"] = len(f); idx = [i for i in idx if i not in f]
    if retakes:
        sub = [words[i] for i in idx]
        d = find_retakes(sub)
        stats["retake_words"] = len(d); idx = [i for k, i in enumerate(idx) if k not in d]
    # gom từ thành đoạn liền nhau
    ranges: list[list[float]] = []
    owner: list[int] = []
    prev = None
    for i in idx:
        w = words[i]
        a, b = max(lo, w["t0"] - pad_in), min(hi, w["t1"] + pad_out)
        contiguous = prev is not None and i == prev + 1
        if ranges and (w["t0"] - ranges[-1][1] + pad_out <= silence) and (contiguous or w["t0"] - ranges[-1][1] < 0.05):
            ranges[-1][1] = max(ranges[-1][1], b)
        elif ranges and a <= ranges[-1][1]:
            ranges[-1][1] = max(ranges[-1][1], b)
        else:
            ranges.append([a, b])
        owner.append(len(ranges) - 1)
        prev = i
    # đoạn quá ngắn → gộp vào đoạn trước nếu sát
    out_ranges = [(round(a, 3), round(b, 3)) for a, b in ranges if b - a >= min_range]
    # đổi giờ từ sang output
    starts, t = [], 0.0
    for a, b in out_ranges:
        starts.append(t); t += b - a
    ow = []
    for i in idx:
        w = words[i]
        for k, (a, b) in enumerate(out_ranges):
            if a - 1e-3 <= w["t0"] <= b:
                ow.append({**w, "src_t0": w["t0"], "t0": round(starts[k] + w["t0"] - a, 3),
                           "t1": round(starts[k] + min(w["t1"], b) - a, 3), "range": k})
                break
    stats.update(src=round(hi - lo, 2), out=round(t, 2), cuts=max(len(out_ranges) - 1, 0))
    return out_ranges, ow, stats
