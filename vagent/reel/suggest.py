"""Đề xuất nhịp edit như editor chuyên nghiệp (luật trong docs/EDITOR.md) từ lời nói sau khi cắt.

Đầu vào: words theo giờ output [{w, t0, t1, fix?, r?}]. Đầu ra: beats cho reel.yaml (mỗi beat có `auto: true` + `why`).
Không gọi AI — chạy tức thì, không tốn token. Claude/nút "Gợi ý như editor" soát lại và tinh chỉnh sau.
"""
from __future__ import annotations

import re

from .words import norm

Q_END = {"khong", "chua", "nhi", "a", "sao", "ha", "u", "hong", "ko"}
Q_ANY = ["tai sao", "vi sao", "lam sao", "nhu the nao", "the nao", "bao nhieu", "co nen", "co phai", "la gi", "o dau", "tu dau",
         "khi nao", "bao gio", "ai la"]
CTA = ["inbox", "nhan tin", "dang ky", "lien he", "follow", "comment", "binh luan", "de lai", "link", "goi ngay", "dang ki", "theo doi"]
EMPH = ["rat", "cuc ky", "quan trong nhat", "bi quyet", "chac chan", "dac biet", "hoan toan", "tuyet doi", "sieu", "nhat dinh"]
TURN = ["nhung ma", "nhung", "the ma", "bat ngo", "tuy nhien", "thuc ra", "su that la"]
LIST = [["thu nhat", "thu hai", "thu ba", "thu tu"], ["mot la", "hai la", "ba la"], ["dau tien", "tiep theo", "cuoi cung"]]
NUMW = {"mot": 1, "hai": 2, "ba": 3, "bon": 4, "nam": 5, "sau": 6, "bay": 7, "tam": 8, "chin": 9, "muoi": 10, "tram": 100}
UNIT = {"phan tram": "%", "diem": "điểm", "offer": "offer", "nguoi": "người", "nam": "năm", "thang": "tháng", "ngay": "ngày",
        "trieu": "triệu", "ty": "tỷ", "lan": "lần", "mon": "môn", "hoc vien": "học viên", "truong": "trường"}
END_P = {"nhe", "nha", "a", "do", "day", "nhi", "luon", "roi", "thoi", "vay", "ha", "hen", "ne"}


def _sentences(words, gap=0.25):
    out, cur = [], []
    for i, w in enumerate(words):
        if cur:
            prev = words[cur[-1]]
            if w["t0"] - prev["t1"] > gap or w.get("r") != prev.get("r") or norm(prev["w"]) in END_P and len(cur) >= 4:
                out.append(cur); cur = []
        cur.append(i)
    if cur: out.append(cur)
    # câu quá ngắn (1–2 từ, thường do ngập ngừng) → gộp vào câu sau
    merged = []
    for s in out:
        if merged and len(merged[-1]) <= 2: merged[-1] = merged[-1] + s
        else: merged.append(s)
    # câu dài (ASR không có dấu câu) → cắt ở từ mở vế: thì, hãy, nhưng, nên…
    OPEN = {"hay", "nhung", "nen", "de", "thi", "con", "neu", "vi", "ma"}
    res = []
    for s in merged:
        while len(s) > 9:
            k = next((j for j in range(4, len(s) - 2) if norm(words[s[j]]["w"]) in OPEN), None)
            if k is None:
                if len(s) <= 16: break
                k = 12
            res.append(s[:k]); s = s[k:]
        res.append(s)
    return res


def _toks(words, s): return [norm(words[i]["w"]) for i in s]


def _has(toks, phrase):
    p = phrase.split(); n = len(p)
    return next((k for k in range(len(toks) - n + 1) if toks[k:k + n] == p), -1)


def anchor(words, i, n=2):
    """cụm lời neo cho từ i (2 từ, kèm #k nếu cụm đó đã xuất hiện trước) — dùng làm `at:` trong reel.yaml."""
    n = min(n, len(words) - i)
    pat = [norm(words[j]["w"]) for j in range(i, i + n)]
    occ = sum(1 for j in range(0, i) if [norm(words[x]["w"]) for x in range(j, min(j + n, len(words)))] == pat) + 1
    ph = " ".join(words[j]["w"] for j in range(i, i + n))
    return ph + (f"#{occ}" if occ > 1 else "")


def _cap(ws): t = " ".join(ws); return t[:1].upper() + t[1:]


def _number(words, s):
    """tìm số trong câu: chữ số, hoặc số đọc bằng chữ + đơn vị → (chỉ số từ, giá trị, nhãn)."""
    toks = _toks(words, s)
    for k, t in enumerate(toks):
        raw = words[s[k]]["w"]
        if re.search(r"\d", raw):
            unit = ""
            for u, lab in UNIT.items():
                if _has(toks[k + 1:k + 3], u) == 0: unit = lab; break
            val = raw + ("%" if unit == "%" else "")
            label = " ".join(words[i]["w"] for i in s[k + 1:k + 5]) if unit != "%" else " ".join(words[i]["w"] for i in s[k + 3:k + 6])
            return k, val, label
        if t in NUMW and k + 1 < len(toks):
            for u, lab in UNIT.items():
                if _has(toks[k + 1:k + 3], u) == 0 and (t != "mot" or u in ("phan tram",)):
                    v = NUMW[t]
                    if k + 1 < len(toks) and toks[k + 1] in ("tram",): v *= 100
                    val = f"{v}%" if lab == "%" else f"{v} {lab}"
                    return k, val, " ".join(words[i]["w"] for i in s[max(0, k - 3):k]) or ""
    return None


def suggest(words: list[dict], total: float, title: str = "", speaker: dict | None = None, keywords=(), brand_words=()) -> list[dict]:
    beats: list[dict] = []
    sents = _sentences(words)
    kw = {norm(k) for k in keywords} | {norm(w["w"]) for w in words if w.get("fix")} | {norm(b) for b in brand_words}

    def add(i, do, why, **kv):
        beats.append({"at": anchor(words, i), "do": do, **kv, "auto": True, "why": why, "_t": words[i]["t0"]})

    # 1. hook
    if sents:
        s0 = sents[0]
        t0k = _toks(words, s0)
        isq = (t0k and t0k[-1] in Q_END) or any(_has(t0k, q) >= 0 for q in Q_ANY)
        text = (title or (_cap([words[i]["w"] for i in s0[:8]]) + ("?" if isq else ""))).upper()
        if len(text.split()) > 9: text = " ".join(text.split()[:8]) + "…"
        end = s0[-1]
        beats.append({"at": "start+0.1", "do": "hook", "text": text, "until": anchor(words, max(s0[0], end - 1)), "auto": True,
                      "why": "3 giây đầu cần câu hook trên màn hình", "_t": 0.1})
    # 2. tên người nói
    if speaker and speaker.get("name"):
        i = next((k for k, w in enumerate(words) if w["t0"] > 0.8), 0)
        add(i, "lower_third", "lần đầu người nói xuất hiện", name=speaker["name"], role=speaker.get("role", ""), until="+3.2")
    qn = 0
    last_behind = -99.0
    seen_kw: set = set()
    for si, s in enumerate(sents):
        toks = _toks(words, s)
        t0 = words[s[0]]["t0"]
        txt = " ".join(toks)
        # 3. câu hỏi
        is_q = (toks and toks[-1] in Q_END and len(toks) >= 4) or any(_has(toks, q) >= 0 for q in Q_ANY)
        if is_q and si > 0:
            qn += 1
            q = _cap([words[i]["w"] for i in s[:11]]).rstrip(".,!?") + "?"
            add(s[0], "question", "người nói đặt câu hỏi → thẻ câu hỏi", n=qn, text=q, until=anchor(words, max(s[0], s[-1] - 1)) + "+0.4")
        # 4. liệt kê
        for grp in LIST:
            hits = [(_has(toks, m), m) for m in grp]
            hits = [(k, m) for k, m in hits if k >= 0]
            if len(hits) >= 2:
                items = [_cap([words[s[k + len(m.split()) + j]]["w"] for j in range(4) if k + len(m.split()) + j < len(s)]) for k, m in hits]
                add(s[hits[0][0]], "checks", "người nói liệt kê → danh sách tick", items=items[:4], until="+4")
                break
        # 5. con số
        nb = _number(words, s)
        if nb:
            k, val, label = nb
            add(s[k], "stat", "có con số → số to trên màn hình", value=val, label=_cap(label.split()[:4]) if label else "", until="+2.6")
        # 6. kêu gọi hành động
        cta = next((c for c in CTA if _has(toks, c) >= 0), None)
        cta_tok = set()
        if cta and (total < 25 or words[s[0]]["t0"] > total * 0.45):
            k = _has(toks, cta)
            phrase = " ".join(words[s[j]]["w"] for j in range(k, min(k + 2 + (cta.count(" ")), len(s)))).upper()
            add(s[k], "popup", "lời kêu gọi → nút nhấn màu nổi", text=phrase, color="accent", until="+2.2")
            cta_tok = set(range(k, k + 3))
            beats.append({"at": anchor(words, s[k]), "do": "flash", "auto": True, "why": "nhấn CTA", "_t": words[s[k]]["t0"] + 0.01})
        # 7. từ khoá / thương hiệu lần đầu → chữ sau người
        for k, t in enumerate(toks):
            if t in kw and t not in seen_kw and k not in cta_tok:
                seen_kw.add(t)
                if words[s[k]]["t0"] - last_behind >= 15 and len(words[s[k]]["w"]) <= 9:
                    add(s[k], "behind", "từ khoá/thương hiệu nhắc lần đầu → chữ lớn sau người", text=words[s[k]]["w"].upper(), until="+2.8")
                    last_behind = words[s[k]]["t0"]
        # 8. nhấn mạnh → punch, bước ngoặt → loé sáng
        e = next((p for p in EMPH if _has(toks, p) >= 0), None)
        if e: add(s[_has(toks, e)], "punch", f"nhấn mạnh “{e}” → zoom giật")
        tr = next((p for p in TURN if _has(toks, p) == 0), None)
        if tr and si > 0: add(s[0], "leak", "bước ngoặt câu chuyện → loé sáng")
    # 9. dày quá → bỏ bớt (cách ≥1,2 s, tối đa 2 lớp cùng lúc); thưa quá → thêm punch mỗi ≤5 s
    beats.sort(key=lambda b: b["_t"])
    kept, last_vis = [], -9.0
    for b in beats:
        vis = b["do"] not in ("punch", "flash", "leak")
        if vis and b["_t"] - last_vis < 1.2 and b["do"] != "hook": continue
        if vis: last_vis = b["_t"]
        kept.append(b)
    times = [0.0] + [b["_t"] for b in kept] + [total]
    extra = []
    for a, bb in zip(times, times[1:]):
        t = a + 4.5
        while t < bb - 1.5:
            i = next((k for k, w in enumerate(words) if w["t0"] >= t and len(w["w"]) >= 3), None)
            if i is None: break
            extra.append({"at": anchor(words, i), "do": "punch", "amount": 0.05, "auto": True, "why": "giữ nhịp: 5 giây chưa có thay đổi",
                          "_t": words[i]["t0"]})
            t = words[i]["t0"] + 4.5
    out = sorted(kept + extra, key=lambda b: b["_t"])
    for b in out: b["t"] = round(b.pop("_t"), 2)
    return out


def describe(beats) -> str:
    NAMES = {"hook": "Hook", "lower_third": "Tên người nói", "question": "Thẻ câu hỏi", "behind": "Chữ sau người", "popup": "Nhãn",
             "chips": "Nhãn liệt kê", "checks": "Danh sách tick", "logos": "Logo", "image": "Ảnh chèn", "video": "Video chèn", "stat": "Số liệu",
             "punch": "Zoom giật", "flash": "Loé trắng", "leak": "Loé màu", "sfx": "Âm thanh"}
    lines = []
    for b in beats:
        t = b.get("t", 0)
        what = b.get("text") or b.get("value") or ", ".join(b.get("items", []) or []) or b.get("name", "")
        lines.append(f"{int(t // 60)}:{t % 60:04.1f}  {NAMES.get(b['do'], b['do'])}{(': ' + str(what)) if what else ''}  — {b.get('why', '')}")
    return "\n".join(lines)
