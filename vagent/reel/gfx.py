"""Thư viện đồ hoạ thương hiệu cho footage người nói. Mỗi hàm trả về list Ov + list SFX (t, tên, dB).
Toạ độ tính theo engine.W/H nên dùng được cả dọc 9:16 và ngang 16:9. Chỉ dùng màu trong engine.C (từ brand kit).
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

from . import engine as E
from .engine import Ov, VidOv, add_shadow, clamp01, font, text_img, to_np


def _rgba(c, a=255): return tuple(c) + (a,)


def box_text(text, size=58, weight="ExtraBold", bg=None, fg=None, maxw=None, pad=(44, 30), radius=26, border=None,
             shadow=True):
    bg = bg or E.C["main"]; fg = fg or E.C["white"]; maxw = maxw or int(E.W * 0.8)
    f = font(weight, size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    lines = balanced(text, f, maxw)
    lh = int(size * 1.25)
    tw = int(max(d0.textlength(l, font=f) for l in lines))
    bw, bh = tw + 2 * pad[0], lh * len(lines) + 2 * pad[1]
    m = 30
    im = Image.new("RGBA", (bw + 2 * m, bh + 2 * m), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([m, m, m + bw, m + bh], radius, fill=_rgba(bg), outline=_rgba(border) if border else None,
                        width=6 if border else 0)
    y = m + pad[1] - int(size * 0.08)
    for l in lines:
        d.text((m + (bw - d.textlength(l, font=f)) / 2, y), l, font=f, fill=_rgba(fg)); y += lh
    return add_shadow(im, 16, 8, 0.45) if shadow else im


def balanced(text, f, maxw):
    """chia dòng cân đối (không để 1 chữ mồ côi ở dòng cuối)."""
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    ws = text.split()
    if d0.textlength(text, font=f) <= maxw or len(ws) < 2: return [text]
    n = 2
    while n < len(ws):
        best = None
        import itertools
        for cuts in itertools.combinations(range(1, len(ws)), n - 1):
            parts = [" ".join(ws[a:b]) for a, b in zip((0,) + cuts, cuts + (len(ws),))]
            lw = [d0.textlength(x, font=f) for x in parts]
            if max(lw) <= maxw and (best is None or max(lw) - min(lw) < best[0]): best = (max(lw) - min(lw), parts)
        if best: return best[1]
        n += 1
    return ws


def S(v): return int(v * min(E.W, E.H) / 1080)  # cỡ chữ theo cạnh ngắn


# ---------- thành phần ----------
def hook(t0, t1, text, **_):
    """câu mở đầu đập xuống (slam) phía trên khung."""
    im = box_text(text.upper(), S(66), "Black", bg=E.C["accent"], maxw=int(E.W * 0.82))
    return [Ov(im, t0, t1, (E.W / 2, E.H * 0.24), anim="slam", out="blur", dur_in=0.35, z=4)], [(t0, "impact", -10)]


def lower_third(t0, t1, name, role="", **_):
    a = box_text(name.upper(), S(54), "Black", bg=E.C["main"], pad=(36, 22), radius=18)
    ims = [a]
    if role: ims.append(box_text(role, S(36), "Bold", bg=E.C["white"], fg=E.C["main"], pad=(30, 16), radius=14))
    w = max(i.width for i in ims); h = sum(i.height for i in ims) - 40 * (len(ims) - 1)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in ims: im.alpha_composite(i, (0, y)); y += i.height - 40
    x = 0.06 * E.W + w / 2
    return [Ov(im, t0, t1, (x, E.H * 0.63), anim="slide_l", out="slide_l", z=3)], [(t0, "swoosh_fast", -12)]


def question(t0, t1, text, n=None, **_):
    """thẻ câu hỏi (#n) — phụ đề tự ẩn trong lúc thẻ hiện."""
    card = box_text(text, S(52), "ExtraBold", bg=E.C["white"], fg=E.C["main"], maxw=int(E.W * 0.74), border=E.C["main"])
    if n is not None:
        b = box_text(f"#{n}", S(46), "Black", bg=E.C["accent"], pad=(26, 12), radius=40)
        im = Image.new("RGBA", (card.width, card.height + b.height // 2), (0, 0, 0, 0))
        im.alpha_composite(card, (0, b.height // 2)); im.alpha_composite(b, (40, 0)); card = im
    y = E.H * (0.68 if E.H > E.W else 0.72)
    return [Ov(card, t0, t1, (E.W / 2, y), anim="pop", out="shrink", z=5, wiggle=2)], [(t0, "question", -10)]


def behind(t0, t1, text, color=None, y=None, size=None, x=0.5, fit=0.94, **_):
    """chữ khổng lồ đặt SAU người."""
    outline = color == "outline"  # chữ trắng viền màu chính + bóng: nổi trên mọi nền
    col = E.C["white"] if outline else (color or E.C["main"])
    sz = size or S(250 if len(text) <= 6 else 170)
    while True:
        im = text_img(text.upper(), sz, "Black", fill=col, shadow=outline, maxw=int(E.W * 0.95), spacing=0.95,
                      **({"stroke": max(6, sz // 18), "stroke_fill": E.C["main"]} if outline else {}))
        if im.width - 80 <= E.W * fit or sz < S(90): break
        sz = int(sz * 0.9)
    x = min(max(x, (im.width - 80) / 2 / E.W), 1 - (im.width - 80) / 2 / E.W)  # không tràn mép
    return [Ov(im, t0, t1, (E.W * x, E.H * (y or (0.27 if E.H > E.W else 0.3))), anim="blur", out="blur", dur_in=0.5,
               behind=True, float_amp=6)], [(t0, "whoosh_low", -10)]


def popup(t0, t1, text, color="main", y=0.18, x=0.5, rot=-3, **_):
    bg = E.C.get(color, E.C["main"])
    fg = E.C["main"] if color == "white" else E.C["white"]
    im = box_text(text, S(56), "Black", bg=bg, fg=fg)
    x = min(max(x, (im.width - 80) / 2 / E.W), 1 - (im.width - 80) / 2 / E.W)  # không tràn mép
    return [Ov(im, t0, t1, (E.W * x, E.H * y), anim="pop", out="shrink", rot=rot, wiggle=3, z=4)], [(t0, "pop", -10)]


def chips(t0, t1, items, y=0.2, gap=0.35, light=False, **_):
    """các nhãn hiện lần lượt (xếp dọc), màu luân phiên. light: nền trắng chữ màu chính (nổi trên nền màu thương hiệu)."""
    ovs, sfx = [], []
    cols = ["main", "accent", "info", "hl"]
    ims = [box_text(t, S(48), "ExtraBold", bg=E.C["white"], fg=E.C[cols[i % 2]], pad=(34, 20)) if light else
           box_text(t, S(48), "ExtraBold", bg=E.C[cols[i % 4]], pad=(34, 20)) for i, t in enumerate(items)]
    step = (ims[0].height - 34) if ims else 0
    y0 = E.H * y
    for i, im in enumerate(ims):
        ti = t0 + i * gap
        ovs.append(Ov(im, ti, t1, (E.W / 2 + (-1) ** i * S(40), y0 + i * step), anim="pop", out="shrink", rot=(-1) ** i * 2, z=4))
        sfx.append((ti, "pop_high", -12))
    return ovs, sfx


def checks(t0, t1, items, y=0.18, gap=0.5, marks=None, **_):
    """danh sách tick ✓ hiện từng dòng."""
    ovs, sfx = [], []
    for i, t in enumerate(items):
        f = font("ExtraBold", S(46)); d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        tw = int(d0.textlength(t, font=f)); r = S(34)
        im = Image.new("RGBA", (tw + 3 * r + 80, 2 * r + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 10, im.width - 1, im.height - 10], 24, fill=_rgba(E.C["white"], 235))
        d.ellipse([16, 20, 16 + 2 * r, 20 + 2 * r], fill=_rgba(E.C["info"]))
        d.line([(16 + r * 0.55, 20 + r * 1.05), (16 + r * 0.9, 20 + r * 1.4), (16 + r * 1.5, 20 + r * 0.65)], fill=_rgba(E.C["white"]), width=max(4, r // 5))
        d.text((2 * r + 40, 20 + r - S(46) * 0.62), t, font=f, fill=_rgba(E.C["main"]))
        im = add_shadow(im, 10, 5, 0.35)
        ti = marks[i] if marks and i < len(marks) else t0 + i * gap
        ovs.append(Ov(im, ti, t1, (E.W / 2, E.H * y + i * (im.height + 6)), anim="arc_r", out="fade", z=4))
        sfx.append((ti, "ding", -13))
    return ovs, sfx


def logos(t0, t1, files, y=0.3, gap=0.22, title=None, **_):
    """hàng logo nảy lần lượt (trên thẻ trắng)."""
    ovs, sfx = [], []
    n = len(files); cell = min(int(E.W * 0.86 / max(n, 1)), S(300))
    if title:
        ovs += [Ov(box_text(title, S(60), "Black", bg=E.C["accent"]), t0, t1, (E.W / 2, E.H * y - cell * 0.85), anim="slam", out="blur", z=4)]
        sfx.append((t0, "taiko", -8)); t0 += 0.45
    for i, fp in enumerate(files):
        lg = Image.open(fp).convert("RGBA"); lg.thumbnail((cell - 60, cell - 60))
        card = Image.new("RGBA", (cell - 16, cell - 16), (0, 0, 0, 0))
        ImageDraw.Draw(card).rounded_rectangle([0, 0, card.width - 1, card.height - 1], 26, fill=_rgba(E.C["white"]))
        card.alpha_composite(lg, ((card.width - lg.width) // 2, (card.height - lg.height) // 2))
        x = E.W / 2 + (i - (n - 1) / 2) * cell
        ovs.append(Ov(add_shadow(card, 12, 6, 0.35), t0 + i * gap, t1, (x, E.H * y), anim="drop", out="shrink", z=4))
        sfx.append((t0 + i * gap, "pop_high", -14))
    return ovs, sfx


def image(t0, t1, path, y=0.27, w=0.86, h=None, **_):
    """ảnh/video chèn trong khung bo góc (B-roll, quay màn hình). Dọc: nửa trên + đẩy người xuống (split)."""
    bw = int(E.W * w); bh = int(E.H * (h or (0.36 if E.H > E.W else 0.55)))
    o = VidOv(path, t0, t1, (E.W / 2, E.H * y), (bw, bh), anim="slide_down", out="up", dur_in=0.5, dur_out=0.35, z=2)
    return [o], [(t0, "whoosh", -12)]


def stat(t0, t1, value, label="", y=0.22, light=False, **_):
    a = text_img(str(value), S(200), "Black", fill=E.C["hl"], stroke=S(10), stroke_fill=E.C["main"])
    ovs = [Ov(a, t0, t1, (E.W / 2, E.H * y), anim="slam", out="blur", z=4)]
    if label:
        ovs.append(Ov(box_text(label, S(46), "ExtraBold", bg=E.C["white"] if light else E.C["main"], fg=E.C["main"] if light else None), t0 + 0.25, t1, (E.W / 2, E.H * y + a.height * 0.5), anim="slide_up", out="fade", z=4))
    return ovs, [(t0, "taiko", -8)]


def watermark(t0, t1, logo_path, ratio=0.16, position="tr", pill=True, width_ratio=None, **_):
    """logo xuyên suốt. position: tr (phải trên, mặc định) | tc (giữa trên) | tl; pill=False → logo trần (logo tự có viền/bóng)."""
    lg = Image.open(logo_path).convert("RGBA"); w = int(min(E.W, E.H) * (width_ratio or ratio))
    lg = lg.resize((w, int(lg.height * w / lg.width)), Image.LANCZOS)
    if pill:
        im = Image.new("RGBA", (lg.width + 36, lg.height + 24), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], im.height // 2, fill=_rgba(E.C["white"], 225))
        im.alpha_composite(lg, (18, 12))
    else:
        im = lg
    y = E.H * 0.04 + im.height / 2
    x = {"tc": E.W / 2, "tl": E.W * 0.04 + im.width / 2}.get(position, E.W - im.width / 2 - E.W * 0.04)
    return [Ov(im, t0, t1, (x, y), anim="fade", dur_in=0.6, z=1)], []


def outro_plate(path: Path, logo_path, headline, cta, contact=""):
    """khung nền outro tĩnh (lưới phối cảnh trắng như brand guideline) → ảnh PNG."""
    im = Image.new("RGBA", (E.W, E.H), _rgba(E.C["white"]))
    d = ImageDraw.Draw(im)
    g = int(min(E.W, E.H) / 12)
    tint = (230, 239, 255, 255)
    for x in range(0, E.W, g): d.line([(x, 0), (x, E.H)], fill=tint, width=2)
    for y in range(0, E.H, g): d.line([(0, y), (E.W, y)], fill=tint, width=2)
    d.rectangle([0, E.H - S(26), E.W, E.H], fill=_rgba(E.C["main"]))
    im.save(path)
    return path


def outro(t0, t1, logo_path, headline, cta, contact="", **_):
    ovs, sfx = [], []
    y = E.H * (0.2 if E.H > E.W else 0.12)
    if logo_path:
        lg = Image.open(logo_path).convert("RGBA"); lg = lg.crop(lg.getbbox())
        w = int(min(E.W * 0.5, E.H * 0.26 * lg.width / lg.height))
        lg = lg.resize((w, int(lg.height * w / lg.width)), Image.LANCZOS)
        ovs.append(Ov(lg, t0 + 0.1, t1, (E.W / 2, y + lg.height / 2), anim="pop", out="none", z=2)); sfx.append((t0 + 0.1, "whoosh", -10))
        y += lg.height + S(60)
    hl = text_img(headline, S(66), "Black", fill=E.C["main"], shadow=False, maxw=int(E.W * 0.84)) if headline else None
    if hl:
        ovs.append(Ov(hl, t0 + 0.45, t1, (E.W / 2, y + hl.height / 2 - 40), anim="slide_up", out="none", z=2)); y += hl.height - 40
    btn = box_text(cta, S(54), "Black", bg=E.C["accent"], pad=(56, 30), radius=60)
    by = y + btn.height / 2 + S(30)
    ovs.append(Ov(btn, t0 + 0.9, t1, (E.W / 2, by), anim="pop", out="none", z=3)); sfx.append((t0 + 0.9, "pop", -10))
    # con trỏ bấm nút
    cur = Image.new("RGBA", (S(90), S(110)), (0, 0, 0, 0)); u = S(90) / 90
    ImageDraw.Draw(cur).polygon([(8 * u, 4 * u), (8 * u, 92 * u), (30 * u, 72 * u), (46 * u, 104 * u), (60 * u, 97 * u), (44 * u, 66 * u), (74 * u, 64 * u)],
                                fill=_rgba(E.C["white"]), outline=(20, 20, 20, 255))
    ovs.append(Ov(add_shadow(cur, 6, 4, 0.4), t0 + 1.6, t1, (E.W / 2 + btn.width * 0.28, by + S(40)), anim="slide_down", out="none", z=6))
    sfx.append((t0 + 2.1, "click", -8)); sfx.append((t0 + 2.15, "success", -12))
    if contact:
        ovs.append(Ov(text_img(contact, S(34), "SemiBold", fill=E.C["info"], shadow=False, maxw=int(E.W * 0.86)), t0 + 1.2, t1,
                      (E.W / 2, by + btn.height / 2 + S(80)), anim="fade", out="none", z=2))
    return ovs, sfx


class _DynOv(Ov):
    """lớp đổi hình theo thời gian (đồng hồ, bảng danh sách) — render(t) → (khoá cache, PIL.Image)."""
    dynamic = True

    def __init__(self, render, t0, t1, pos, **kw):
        self._render, self._cache = render, {}
        _k, im0 = render(t0)
        super().__init__(im0, t0, t1, pos, **kw)

    def source(self, t):
        key, im = self._render(t)
        if key not in self._cache:
            if len(self._cache) > 400: self._cache.clear()
            self._cache[key] = to_np(im) if im.size == self.im.size else to_np(im.resize(self.im.size))
        return self._cache[key]


def timer(t0, t1, start=None, end=0.0, label="", y=0.33, x=0.2, color=None, **_):
    """đồng hồ LED đếm giờ (tạo áp lực "nói hết trong X giây", giữ người xem đến cuối).
    start: số giây hiện lúc đầu (mặc định = thời lượng t1-t0, đếm ngược về `end`). start < end → đếm lên."""
    start = (t1 - t0) if start is None else float(start)
    col = E.C.get(color or "accent", E.C["accent"])
    f = font("Black", S(84))
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    cw = int(max(d0.textlength(ch, font=f) for ch in "0123456789")) + S(4)  # ô cố định mỗi chữ số
    dw = int(d0.textlength(".", font=f)) + S(6)
    sample = f"{start:05.2f}" if max(start, end) < 100 else f"{max(start, end):.0f}"
    tw = sum(dw if ch == "." else cw for ch in sample); th = S(84)
    lab = text_img(label, S(30), "Bold", fill=E.C["white"], shadow=False) if label else None
    W_ = tw + 2 * S(34); H_ = int(th * 1.35) + (lab.height - 50 if lab else 0)

    def render(t):
        u = clamp01((t - t0) / max(t1 - t0 - 0.2, 0.01))
        v = max(0.0, start + (end - start) * u)
        txt = (f"{v:05.2f}" if max(start, end) < 100 else f"{v:.0f}").rjust(len(sample), "0")[-len(sample):]
        im = Image.new("RGBA", (W_ + 40, H_ + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([20, 20, 20 + W_, 20 + H_], S(18), fill=_rgba(E.C["dark"], 235), outline=_rgba(col), width=max(3, S(4)))
        x = 20 + (W_ - tw) / 2; y0 = 20 + S(14)
        for ch in txt:
            w = dw if ch == "." else cw
            if ch != ".":  # đèn LED tắt phía sau
                ghost = tuple(int(a * 0.85 + b * 0.15) for a, b in zip(E.C["dark"], col)) + (255,)  # màu đục, không thủng nền
                d.text((x + (w - d.textlength("8", font=f)) / 2, y0), "8", font=f, fill=ghost)
            d.text((x + (w - d.textlength(ch, font=f)) / 2, y0), ch, font=f, fill=_rgba(col))
            x += w
        if lab: im.alpha_composite(lab, (int(20 + (W_ - lab.width) / 2), int(20 + th * 1.2 - 40)))
        return txt, add_shadow(im, 12, 6, 0.4)
    cx = min(max(E.W * x, W_ / 2 + E.W * 0.04), E.W - W_ / 2 - E.W * 0.04)
    o = _DynOv(render, t0, t1, (cx, E.H * y), anim="pop", out="shrink", z=4)
    return [o], [(t0, "tick", -12)]


def comment_cta(t0, t1, keyword, note="", y=0.62, **_):
    """CTA kiểu "Comment “ACCA”" (+ dòng phụ: để nhận tài liệu…) — kéo bình luận. Bong bóng chat nảy + lắc."""
    kw = str(keyword).upper()
    f = font("Black", S(70)); d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    txt = f"Comment \u201c{kw}\u201d"
    tw = int(d0.textlength(txt, font=f))
    bub = S(78); pad = S(30)
    W_ = bub + pad + tw + 2 * pad; H_ = int(S(70) * 1.5)
    im = Image.new("RGBA", (W_ + 40, H_ + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + W_, 20 + H_], H_ // 2, fill=_rgba(E.C["white"]))
    # bong bóng chat có đuôi
    bx, by = 20 + pad, 20 + (H_ - bub) // 2
    d.rounded_rectangle([bx, by, bx + bub, by + bub * 0.8], bub // 4, fill=_rgba(E.C["accent"]))
    d.polygon([(bx + bub * 0.22, by + bub * 0.75), (bx + bub * 0.18, by + bub), (bx + bub * 0.48, by + bub * 0.78)], fill=_rgba(E.C["accent"]))
    for i in range(3):
        cx = bx + bub * (0.28 + 0.22 * i); cy = by + bub * 0.4; rr = bub * 0.07
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=_rgba(E.C["white"]))
    d.text((bx + bub + pad, 20 + (H_ - S(70) * 1.18) / 2), txt, font=f, fill=_rgba(E.C["main"]))
    ovs = [Ov(add_shadow(im, 16, 8, 0.45), t0, t1, (E.W / 2, E.H * y), anim="bounce", out="shrink", dur_in=0.5, wiggle=3, z=5)]
    sfx = [(t0, "notification", -10)]
    if note:
        ovs.append(Ov(box_text(note, S(40), "ExtraBold", bg=E.C["main"], pad=(30, 16)), t0 + 0.35, t1,
                      (E.W / 2, E.H * y + H_ * 0.85), anim="slide_up", out="fade", z=5))
    return ovs, sfx


def board(t0, t1, items, title="", sub="", y=0.3, marks=None, **_):
    """bảng danh sách dày (kiểu "20 nguyên lý trong 30 giây"): hiện cả bảng, dòng đang nói tô màu nhấn.
    marks: mốc giây (tuyệt đối) bắt đầu từng mục; không có thì chia đều t0→t1. Hơn 8 mục → 2 cột."""
    n = len(items); cols = 2 if n > 8 else 1
    rows = math.ceil(n / cols)
    fs = S(40 if n <= 8 else 32 if n <= 16 else 28)
    f = font("Bold", fs); ft = font("Black", int(fs * 1.5)); fsub = font("Medium", int(fs * 0.85))
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    colw = int(max(d0.textlength(f"{i + 1}. {t}", font=f) for i, t in enumerate(items))) + S(30)
    lh = int(fs * 1.38)
    top = (int(fs * 1.9) if title else 0) + (int(fs * 1.2) if sub else 0) + S(16)
    W_ = min(int(E.W * 0.94), cols * colw + S(50)); H_ = top + rows * lh + S(24)
    times = marks or [t0 + (t1 - t0) * i / n for i in range(n)]

    def render(t):
        cur = max([i for i, m in enumerate(times) if m <= t + 1e-3] or [-1])
        im = Image.new("RGBA", (W_ + 40, H_ + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([20, 20, 20 + W_, 20 + H_], S(22), fill=_rgba(E.C["dark"], 200))
        yy = 20 + S(14)
        if title:
            d.text((20 + (W_ - d.textlength(title, font=ft)) / 2, yy), title, font=ft, fill=_rgba(E.C["white"])); yy += int(fs * 1.9)
        if sub:
            d.text((20 + (W_ - d.textlength(sub, font=fsub)) / 2, yy - S(8)), sub, font=fsub, fill=_rgba(E.C["tint"])); yy += int(fs * 1.2)
        for i, tx in enumerate(items):
            c, rr = divmod(i, rows)
            x = 20 + S(26) + c * (W_ - S(30)) / cols; yy2 = 20 + top + rr * lh
            col = E.C["hl"] if i == cur else (E.C["white"] if i < cur or cur < 0 else (210, 210, 210))
            d.text((x, yy2), f"{i + 1}. {tx}", font=f, fill=_rgba(col) if i <= cur or cur < 0 else _rgba(col, 170))
        return cur, add_shadow(im, 14, 6, 0.35)
    o = _DynOv(render, t0, t1, (E.W / 2, E.H * y), anim="fade", out="fade", dur_in=0.3, z=3)
    return [o], [(t0, "whoosh", -14)] + [(m, "tick", -20) for m in times[1:]]


KINDS = {"hook": hook, "lower_third": lower_third, "question": question, "behind": behind, "popup": popup, "chips": chips,
         "checks": checks, "logos": logos, "image": image, "video": image, "stat": stat, "timer": timer,
         "comment_cta": comment_cta, "board": board}
