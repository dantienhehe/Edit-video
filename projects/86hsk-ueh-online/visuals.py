"""Minh hoạ động cho MNS-003 (86HSK) — vẽ bằng PIL theo brand kit 86HSK, xuất mp4 930x690 (khung `video` của reel, khung dọc).
python3 projects/86hsk-ueh-online/visuals.py [tên...]  → broll/vis_<tên>.mp4"""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

P = Path(__file__).resolve().parent
FONTS = P.parents[1] / "brands/86hsk/fonts"
CJK = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
W, H, FPS = 930, 690, 30
RED, RED2, GOLD, CREAM, DARK, WHITE = (181, 17, 12), (215, 38, 30), (236, 176, 93), (255, 243, 230), (122, 11, 8), (255, 255, 255)
TINT = (253, 227, 220)


def F(size, w="Black"): return ImageFont.truetype(str(FONTS / f"Montserrat-{w}.ttf"), size)
def CJ(size): return ImageFont.truetype(CJK, size, index=2)  # SC


def clamp(x): return max(0.0, min(1.0, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x, s=1.7): x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def prog(t, t0, d=0.35): return clamp((t - t0) / d)


def bg():
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 46): d.line([(x, 0), (x, H)], fill=TINT, width=2)
    for y in range(0, H, 46): d.line([(0, y), (W, y)], fill=TINT, width=2)
    return im


def paste(base, el, cx, cy, s=1.0, a=1.0, rot=0.0):
    if s <= 0.01 or a <= 0.01: return
    if s != 1.0: el = el.resize((max(1, int(el.width * s)), max(1, int(el.height * s))), Image.LANCZOS)
    if rot: el = el.rotate(rot, resample=Image.BICUBIC, expand=True)
    if a < 1.0:
        al = el.getchannel("A").point(lambda v: int(v * a)); el = el.copy(); el.putalpha(al)
    base.paste(el, (int(cx - el.width / 2), int(cy - el.height / 2)), el)


def card(w, h, fill=WHITE, r=26, outline=None, ow=0, shadow=True):
    pad = 24
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad + 4, pad + 10, pad + w + 4, pad + h + 10], r, fill=(90, 10, 5, 80))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(im).rounded_rectangle([pad, pad, pad + w, pad + h], r, fill=fill, outline=outline, width=ow)
    return im


def text_el(txt, font, fill=DARK, stroke=0, sfill=WHITE):
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    l, t, r, b = d0.textbbox((0, 0), txt, font=font, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - t), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    return im


def pill(txt, font, bgc=RED, fg=WHITE, padx=26, pady=14):
    t = text_el(txt, font, fg)
    c = card(t.width + 2 * padx, t.height + 2 * pady, fill=bgc, r=(t.height + 2 * pady) // 2)
    c.paste(t, ((c.width - t.width) // 2, (c.height - t.height) // 2), t)
    return c


def check_icon(r=26, col=RED):
    im = Image.new("RGBA", (2 * r + 4, 2 * r + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([2, 2, 2 * r + 2, 2 * r + 2], fill=col)
    d.line([(r * 0.55 + 2, r * 1.05 + 2), (r * 0.9 + 2, r * 1.4 + 2), (r * 1.5 + 2, r * 0.7 + 2)], fill=WHITE, width=max(4, r // 5), joint="curve")
    return im


def title(base, t, txt, y=62, t0=0.0):
    k = back(prog(t, t0, 0.4))
    paste(base, text_el(txt, F(46), RED), W / 2, y, s=0.6 + 0.4 * k, a=clamp(k * 1.5))


# ---------- cảnh ----------
def v_cv(t, dur):
    im = bg(); title(im, t, "CV NỔI BẬT CẦN GÌ?")
    c = card(560, 470); d = ImageDraw.Draw(c)
    d.ellipse([60, 54, 150, 144], fill=TINT); d.rounded_rectangle([174, 70, 470, 92], 10, fill=TINT); d.rounded_rectangle([174, 108, 400, 126], 9, fill=TINT)
    paste(im, c, W / 2, 380, s=0.85 + 0.15 * back(prog(t, 0.1, 0.45)), a=clamp(prog(t, 0.1, 0.3) * 2))
    rows = [("Chuyên ngành", 0.55), ("Chứng chỉ tiếng Anh", 1.05)]
    for i, (txt, t0) in enumerate(rows):
        k = ease_out(prog(t, t0, 0.35)); y = 330 + i * 78
        paste(im, check_icon(22), 300 - 40 * (1 - k), y, a=k)
        paste(im, text_el(txt, F(32, "ExtraBold"), DARK), 300 + 40 + text_el(txt, F(32, "ExtraBold")).width / 2 - 40 * (1 - k) + 20, y, a=k)
    k = prog(t, 1.75, 0.45)
    if k > 0:
        row = text_el("Chứng chỉ tiếng Trung", F(32, "ExtraBold"), RED)
        paste(im, check_icon(22, GOLD), 300, 486, a=ease_out(k)); paste(im, row, 340 + row.width / 2, 486, a=ease_out(k))
        st = pill("HSK", F(64), RED, WHITE, 34, 14)
        s = 2.4 - 1.4 * back(k, 2.2)
        paste(im, st, 690, 250, s=s, a=clamp(k * 3), rot=-12)
    k = back(prog(t, 2.4, 0.4))
    paste(im, pill("+ LỢI THẾ ỨNG TUYỂN", F(30), GOLD, DARK), W / 2, 625, s=0.5 + 0.5 * k, a=clamp(k * 2))
    return im


DAYS = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


def grid(im, x0=95, y0=150, cw=106, rh=96, rows=4):
    d = ImageDraw.Draw(im)
    for i, dd in enumerate(DAYS):
        tx = text_el(dd, F(26), RED); paste(im, tx, x0 + i * cw + cw / 2, y0 - 26)
    for r in range(rows):
        for i in range(7):
            d.rounded_rectangle([x0 + i * cw + 5, y0 + r * rh + 5, x0 + (i + 1) * cw - 5, y0 + (r + 1) * rh - 5], 12, fill=WHITE, outline=TINT, width=2)
    return x0, y0, cw, rh


def block(txt, w, h, col, fg=WHITE, size=19):
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 12, fill=col)
    f = F(size, "ExtraBold"); words = txt.split(); lines = [" ".join(words[: (len(words) + 1) // 2]), " ".join(words[(len(words) + 1) // 2:])] if len(txt) > 6 and len(words) > 1 else [txt]
    lines = [l for l in lines if l]
    for j, l in enumerate(lines):
        tw = d.textlength(l, font=f); d.text(((w - tw) / 2, h / 2 - len(lines) * (size + 3) / 2 + j * (size + 4)), l, font=f, fill=fg)
    return c


def v_lich_kin(t, dur):
    im = bg(); title(im, t, "LỊCH HỌC KÍN MÍT", 52)
    x0, y0, cw, rh = grid(im)
    items = ["Đi học", "Bài tập nhóm", "Thuyết trình", "Deadline", "CLB", "Làm thêm", "Đi học", "Deadline", "Họp nhóm", "Thuyết trình",
             "Đi học", "Bài tập nhóm", "Deadline", "Thi giữa kỳ", "Làm thêm", "Đi học", "CLB", "Bài tập nhóm", "Deadline", "Họp nhóm",
             "Đi học", "Thuyết trình", "Làm thêm", "Deadline", "Đi học", "CLB", "Deadline", "Bài tập nhóm"]
    cols = [RED, RED2, DARK, RED, RED2, DARK, RED]
    rng = np.random.default_rng(3); order = rng.permutation(28)
    for n, idx in enumerate(order):
        r, i = divmod(int(idx), 7)
        t0 = 0.15 + n * min(0.11, (dur - 1.2) / 28)
        k = prog(t, t0, 0.28)
        if k <= 0: continue
        b = block(items[n % len(items)], cw - 12, rh - 12, cols[(r + i) % len(cols)])
        cy = y0 + r * rh + rh / 2 - 60 * (1 - ease_out(k))
        paste(im, b, x0 + i * cw + cw / 2, cy, s=0.9 + 0.1 * back(k), a=clamp(k * 2))
    k = back(prog(t, dur - 0.9, 0.35))
    paste(im, pill("HẾT CHỖ CHO NGOẠI NGỮ?", F(34), GOLD, DARK), W / 2, 600, s=0.4 + 0.6 * k, a=clamp(k * 2), rot=-3)
    return im


def house(r=34, col=RED):
    im = Image.new("RGBA", (2 * r + 8, 2 * r + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(4, r + 4), (r + 4, 4), (2 * r + 4, r + 4)], fill=col)
    d.rectangle([r * 0.4 + 4, r + 2, r * 1.6 + 4, 2 * r + 4], fill=col)
    d.rectangle([r * 0.85 + 4, r * 1.35 + 4, r * 1.15 + 4, 2 * r + 4], fill=WHITE)
    return im


def v_lich_2buoi(t, dur):
    im = bg(); title(im, t, "CHỈ 2 BUỔI / TUẦN", 52)
    x0, y0, cw, rh = grid(im)
    for n, (i, r) in enumerate([(1, 3), (4, 3)]):
        k = prog(t, 0.45 + n * 0.45, 0.35)
        if k <= 0: continue
        b = block("86HSK online", cw - 12, rh - 12, RED, size=17)
        paste(im, b, x0 + i * cw + cw / 2, y0 + r * rh + rh / 2, s=1.6 - 0.6 * back(k, 2.0), a=clamp(k * 3))
    # còn trống: chấm nhẹ
    k = back(prog(t, 1.6, 0.4))
    tx = text_el("Học tại nhà · không mất giờ di chuyển", F(25, "ExtraBold"), DARK)
    row = Image.new("RGBA", (tx.width + 110, 90), (0, 0, 0, 0))
    hs = house(32); row.paste(hs, (10, 10), hs); row.paste(tx, (100, 45 - tx.height // 2), tx)
    c = card(row.width + 30, row.height + 10, WHITE, 45); c.paste(row, (36, 28), row)
    paste(im, c, W / 2, 612, s=0.5 + 0.5 * k, a=clamp(k * 2))
    return im


def doc_icon(kind, r=58):
    im = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 2 * r - 1, 2 * r - 1], 26, fill=RED)
    if kind == "doc":
        d.rounded_rectangle([r * 0.55, r * 0.4, r * 1.45, r * 1.6], 8, fill=WHITE)
        for k in range(4): d.line([(r * 0.72, r * (0.65 + k * 0.25)), (r * 1.28, r * (0.65 + k * 0.25))], fill=RED, width=5)
    elif kind == "pen":
        d.polygon([(r * 0.5, r * 1.5), (r * 0.62, r * 1.15), (r * 1.3, r * 0.45), (r * 1.55, r * 0.7), (r * 0.85, r * 1.4)], fill=WHITE)
    else:
        d.polygon([(r * 0.75, r * 0.55), (r * 0.75, r * 1.45), (r * 1.5, r)], fill=WHITE)
    return im


def v_luutru(t, dur):
    im = bg(); title(im, t, "THEO SÁT TỪNG BUỔI", 52)
    # hệ thống
    k = back(prog(t, 0.1, 0.45))
    sysc = card(640, 130, RED, 30)
    tx = text_el("LƯU TRÊN HỆ THỐNG", F(40), WHITE); sysc.paste(tx, ((sysc.width - tx.width) // 2, (sysc.height - tx.height) // 2), tx)
    paste(im, sysc, W / 2, 420, s=0.6 + 0.4 * k, a=clamp(k * 2))
    for n, (kind, lab) in enumerate([("doc", "Tài liệu"), ("pen", "Bài tập"), ("play", "Bản ghi")]):
        t0 = 0.45 + n * 0.4; k = prog(t, t0, 0.5)
        if k <= 0: continue
        x = W / 2 + (n - 1) * 230
        y = 215 + 40 * math.sin(math.pi * clamp(k)) * 0
        ic = doc_icon(kind)
        paste(im, ic, x, y - 30 * (1 - back(k)), s=0.5 + 0.5 * back(k), a=clamp(k * 2))
        paste(im, text_el(lab, F(28, "ExtraBold"), DARK), x, y + 82, a=ease_out(k))
        # mũi tên xuống
        if k > 0.6:
            d = ImageDraw.Draw(im); a = clamp((k - 0.6) * 3)
            d.line([(x, y + 110), (x, y + 110 + 30 * a)], fill=GOLD, width=6)
    k = back(prog(t, 2.0, 0.4))
    paste(im, pill("Trợ giảng giải đáp · chữa bài", F(30), GOLD, DARK), W / 2, 580, s=0.5 + 0.5 * k, a=clamp(k * 2), rot=-2)
    return im


def tile(ch, hv, nghia, s=150):
    c = card(s, s + 70, WHITE, 22, outline=RED, ow=5)
    ct = text_el(ch, CJ(int(s * 0.62)), RED); c.paste(ct, ((c.width - ct.width) // 2, 24 + int(s * 0.12)), ct)
    t1 = text_el(hv, F(22, "Black"), DARK); c.paste(t1, ((c.width - t1.width) // 2, 24 + s - 6), t1)
    t2 = text_el(nghia, F(19, "SemiBold"), RED); c.paste(t2, ((c.width - t2.width) // 2, 24 + s + 26), t2)
    return c


def v_domino(t, dur):
    im = bg(); title(im, t, "PHƯƠNG PHÁP DOMINO", 52)
    tiles = [("木", "MỘC", "cây"), ("林", "LÂM", "rừng"), ("森", "SÂM", "rừng rậm")]
    xs = [W / 2 - 280, W / 2, W / 2 + 280]
    for n, (ch, hv, ng) in enumerate(tiles):
        t0 = 0.25 + n * 0.55; k = prog(t, t0, 0.45)
        if k <= 0: continue
        # domino: đổ từ nghiêng sang đứng
        rot = 38 * (1 - back(k, 1.4)) if n else 0
        paste(im, tile(ch, hv, ng), xs[n], 330, s=0.6 + 0.4 * back(k), a=clamp(k * 2.5), rot=rot)
        if n:
            d = ImageDraw.Draw(im); a = clamp(prog(t, t0 - 0.15, 0.3))
            xa, xb = xs[n - 1] + 95, xs[n - 1] + 95 + (xs[n] - xs[n - 1] - 190) * a
            d.line([(xa, 330), (xb, 330)], fill=GOLD, width=8)
            if a > 0.95: d.polygon([(xb + 4, 330), (xb - 14, 318), (xb - 14, 342)], fill=GOLD)
    k = back(prog(t, 2.0, 0.4))
    paste(im, pill("Hiểu nghĩa gốc → nhớ cả chuỗi từ", F(30), RED, WHITE), W / 2, 590, s=0.5 + 0.5 * k, a=clamp(k * 2))
    return im


def v_lotrinh(t, dur):
    im = bg(); title(im, t, "LỘ TRÌNH RÕ RÀNG", 52)
    d = ImageDraw.Draw(im)
    pts = [(150, 500), (330, 420), (520, 340), (720, 260)]
    labs = ["HSK 1", "HSK 2", "HSK 3", "HSK 4"]
    k = ease_out(prog(t, 0.2, 1.6))
    # đường đi
    seg_n = (len(pts) - 1) * k
    for i in range(len(pts) - 1):
        a = clamp(seg_n - i)
        if a <= 0: break
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        d.line([(x1, y1), (x1 + (x2 - x1) * a, y1 + (y2 - y1) * a)], fill=GOLD, width=14)
    for i, ((x, y), lab) in enumerate(zip(pts, labs)):
        kk = back(prog(t, 0.2 + i * 0.5, 0.35))
        if kk <= 0: continue
        node = Image.new("RGBA", (80, 80), (0, 0, 0, 0)); nd = ImageDraw.Draw(node)
        nd.ellipse([4, 4, 76, 76], fill=RED if i < 3 else RED2, outline=WHITE, width=6)
        paste(im, node, x, y, s=kk)
        paste(im, pill(lab, F(26), WHITE if i < 3 else RED, RED if i < 3 else WHITE, 18, 8), x, y + 72, s=kk)
    k = back(prog(t, 1.9, 0.4))
    flag = pill("CAM KẾT ĐẦU RA", F(30), RED2, WHITE)
    paste(im, flag, 690, 160, s=0.4 + 0.6 * k, a=clamp(k * 2), rot=4)
    return im



# ---------- CV + chứng chỉ HSK (hình minh hoạ, không phải giấy thật) ----------
INK = (40, 40, 48); GREY = (150, 150, 160); LINE = (226, 226, 232)


def silhouette(r=58):
    im = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 2 * r - 1, 2 * r - 1], 18, fill=TINT)
    d.ellipse([r * 0.62, r * 0.32, r * 1.38, r * 1.08], fill=(232, 160, 140))
    d.chord([r * 0.25, r * 1.05, r * 1.75, r * 2.6], 180, 360, fill=RED)
    d.pieslice([r * 0.55, r * 0.2, r * 1.45, r * 0.95], 180, 360, fill=(110, 50, 30))  # tóc
    return im


def cv_paper(stage=3, w=430, h=600):
    """tờ CV A4: ảnh, tên, mục học vấn/kinh nghiệm/chứng chỉ. stage: số dòng chứng chỉ đã hiện (1..3)."""
    c = card(w, h, WHITE, 12)
    d = ImageDraw.Draw(c); o = 24
    d.rectangle([o, o, o + w, o + 120], fill=RED)
    sil = silhouette(46); c.paste(sil, (o + 24, o + 14), sil)
    d.text((o + 140, o + 26), "NGUYỄN MINH ANH", font=F(26), fill=WHITE)
    d.text((o + 140, o + 64), "Sinh viên năm 2 · UEH", font=F(19, "SemiBold"), fill=(255, 225, 220))
    y = o + 150
    for head, lines in [("HỌC VẤN", ["Đại học Kinh tế TP.HCM (UEH)"]), ("KINH NGHIỆM", ["Thực tập sinh Marketing", "CLB Kinh doanh quốc tế"])]:
        d.text((o + 28, y), head, font=F(19), fill=RED); d.line([(o + 28, y + 28), (o + w - 28, y + 28)], fill=LINE, width=2); y += 40
        for l in lines: d.text((o + 28, y), "• " + l, font=F(18, "Medium"), fill=INK); y += 30
        y += 14
    d.text((o + 28, y), "CHỨNG CHỈ", font=F(19), fill=RED); d.line([(o + 28, y + 28), (o + w - 28, y + 28)], fill=LINE, width=2); y += 42
    rows = [("Chuyên ngành: Kinh doanh quốc tế", INK), ("IELTS 7.0", INK), ("HSK 4 — Tiếng Trung", RED)]
    for i, (l, col) in enumerate(rows[:stage]):
        ck = check_icon(13, RED if i < 2 else GOLD); c.paste(ck, (o + 28, y - 2), ck)
        d.text((o + 64, y), l, font=F(19, "Bold" if i == 2 else "Medium"), fill=col); y += 36
    return c


def hsk_cert(w=360, h=250):
    """chứng chỉ HSK minh hoạ (ghi rõ MINH HOẠ)."""
    c = card(w, h, (255, 250, 238), 10)
    d = ImageDraw.Draw(c); o = 24
    d.rectangle([o + 8, o + 8, o + w - 8, o + h - 8], outline=GOLD, width=4)
    d.rectangle([o + 16, o + 16, o + w - 16, o + h - 16], outline=(240, 210, 160), width=2)
    t = text_el("汉语水平考试", CJ(30), RED); c.paste(t, (o + (w - t.width) // 2, o + 26), t)
    t = text_el("CHỨNG CHỈ HSK 4", F(30), DARK); c.paste(t, (o + (w - t.width) // 2, o + 78), t)
    t = text_el("Chinese Proficiency Test", F(16, "SemiBold"), GREY); c.paste(t, (o + (w - t.width) // 2, o + 120), t)
    d.text((o + 34, o + 160), "Điểm:", font=F(20, "SemiBold"), fill=INK); d.text((o + 102, o + 152), "250+", font=F(32), fill=RED)
    seal = Image.new("RGBA", (82, 82), (0, 0, 0, 0)); sd = ImageDraw.Draw(seal)
    sd.ellipse([2, 2, 80, 80], outline=RED, width=5); sd.ellipse([12, 12, 70, 70], outline=RED, width=2)
    st = text_el("HSK", F(20), RED); seal.paste(st, ((82 - st.width) // 2, (82 - st.height) // 2), st)
    seal = seal.rotate(-12, resample=Image.BICUBIC); c.paste(seal, (o + w - 118, o + h - 118), seal)
    t = text_el("hình minh hoạ", F(13, "SemiBold"), GREY); c.paste(t, (o + 30, o + h - 40), t)
    return c


def v_cv2(t, dur):
    im = bg(); title(im, t, "CV NỔI BẬT CẦN GÌ?", 50)
    stage = 1 + (t > 1.05) + (t > 1.9)
    k = ease_out(prog(t, 0.05, 0.45))
    paste(im, cv_paper(stage), W / 2 - 150 + 0 * k, 390 + 120 * (1 - k), s=0.98, a=clamp(k * 2), rot=2 * (1 - k))
    k = prog(t, 1.9, 0.5)
    if k > 0:
        s = 1.8 - 0.8 * back(k, 1.6)
        paste(im, hsk_cert(), W / 2 + 225, 390 - 40 * (1 - k), s=s * 0.95, a=clamp(k * 3), rot=-7 * back(k))
    k = back(prog(t, 2.7, 0.4))
    paste(im, pill("+ LỢI THẾ ỨNG TUYỂN", F(28), GOLD, DARK), W / 2 + 225, 590, s=0.5 + 0.5 * k, a=clamp(k * 2), rot=-3)
    return im


def still(name, fn):
    out = P / "broll" / f"{name}.png"; fn().save(out); return out


SCENES = {"cv": v_cv, "cv2": v_cv2, "lich_kin": v_lich_kin, "lich_2buoi": v_lich_2buoi, "luutru": v_luutru, "domino": v_domino, "lotrinh": v_lotrinh}
DUR = {"cv": 4.4, "cv2": 4.6, "lich_kin": 4.8, "lich_2buoi": 4.2, "luutru": 5.0, "domino": 3.8, "lotrinh": 3.4}


def render(name, dur=None):
    dur = dur or DUR[name]; out = P / "broll" / f"vis_{name}.mp4"; out.parent.mkdir(exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        p.stdin.write(SCENES[name](i / FPS, dur).convert("RGB").tobytes())
    p.stdin.close(); p.wait()
    return out


if __name__ == "__main__":
    if "stills" in sys.argv:
        def cv_full():
            im = bg(); paste(im, cv_paper(3), W / 2 - 150, 380); paste(im, hsk_cert(), W / 2 + 225, 360, s=0.95, rot=-7)
            paste(im, pill("CV + HSK = LỢI THẾ", F(30), RED, WHITE), W / 2, 625); return im
        print("✓", still("cv_hsk", cv_full)); sys.exit()
    for n in (sys.argv[1:] or SCENES):
        print("✓", render(n))
