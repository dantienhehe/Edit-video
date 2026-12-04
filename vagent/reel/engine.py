"""Engine dựng footage người nói + đồ hoạ điện ảnh, từng frame (numpy/OpenCV). Gốc: video MNS-003 anh Kiên.

- Seg: đoạn footage nguồn (in/out) + camera (push-in, punch, rung tay, dịch khung) + chuyển cảnh vào.
- Ov: lớp RGBA (ảnh/chữ) với hoạt ảnh vào/ra; `behind=True` → đặt SAU người (mask tách người u2net).
- VidOv: video/ảnh chèn (B-roll, quay màn hình, chia đôi khung).
- Captions: phụ đề khớp TỪNG TỪ (từ đang nói đổi màu), từ khoá tô màu nhấn, tự tránh khung bị che.
- Look: chỉnh màu ấm, tối viền, hạt phim, loé sáng màu thương hiệu; chuyển cảnh whip / zoom / flash / glitch / cut.
Kích thước khung: gọi setup(w, h, brand) trước khi dùng (dọc 1080x1920 hoặc ngang 1920x1080).
"""
from __future__ import annotations

import math
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
FONT_DIR = None
C = {}  # màu thương hiệu (RGB tuple): main, accent, hl, info, white, dark
_fc: dict = {}


def hex2rgb(h: str) -> tuple:
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def setup(w: int, h: int, brand=None) -> None:
    global W, H, FONT_DIR, VIG, GRAIN, LUT, _leak
    W, H = w, h
    VIG = GRAIN = LUT = _leak = None
    pal = (brand.data.get("palette", {}) if brand else {}) or {}
    C.update(main=hex2rgb(pal.get("fire_brick", "#B7192F")), accent=hex2rgb(pal.get("neon_pink", "#F60354")),
             hl=hex2rgb(pal.get("yellow", "#FF9101")), info=hex2rgb(pal.get("blue", "#316DD3")), white=(255, 255, 255),
             tint=hex2rgb((pal.get("tints", {}) or {}).get("yellow", ["#FFD398", "#FFEFDA"])[1]))
    # nền hộp phụ đề: màu chính rất tối (cùng sắc độ thương hiệu, không phải màu mới) → tính từ main
    m = np.array(C["main"], float); C["dark"] = tuple(int(x) for x in m * 0.16)
    # viền chữ phụ đề kiểu bold: captions.outline của brand (vd. đen theo brief), mặc định màu chính
    _ol = ((brand.data.get("captions") or {}).get("outline") if brand else None)
    C["cap_stroke"] = hex2rgb(_ol) if _ol else C["main"]
    FONT_DIR = (brand.fonts_dir if brand else None)
    _fc.clear()


# ---------------- easing ----------------
def clamp01(x): return max(0.0, min(1.0, x))
def ease_out_cubic(x): x = clamp01(x); return 1 - (1 - x) ** 3
def ease_in_out(x): x = clamp01(x); return x * x * (3 - 2 * x)
def ease_out_back(x, s=1.70158): x = clamp01(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def spring(x, damp=6.0, freq=2.2):
    if x <= 0: return 0.0
    return 1 - math.exp(-damp * x) * math.cos(freq * 2 * math.pi * x)


# ---------------- chữ ----------------
def font(weight: str, size: int):
    k = (weight, size)
    if k not in _fc:
        cands = []
        if FONT_DIR: cands += [os.path.join(str(FONT_DIR), f"Montserrat-{weight}.ttf")] + \
                [str(p) for p in sorted(__import__("pathlib").Path(str(FONT_DIR)).glob(f"*-{weight}.ttf"))]
        cands += [f"/usr/share/fonts/truetype/be-vietnam-pro/BeVietnamPro-{weight}.ttf", "DejaVuSans-Bold.ttf"]
        for c in cands:
            try: _fc[k] = ImageFont.truetype(c, size); break
            except OSError: continue
    return _fc[k]


def text_img(text, size, weight="Black", fill=None, stroke=0, stroke_fill=None, shadow=True, maxw=None, spacing=1.1,
             align="center"):
    fill = fill or C["white"]; stroke_fill = stroke_fill or C["main"]
    f = font(weight, size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    lines = []
    for para in text.split("\n"):
        if maxw:
            cur = ""
            for wd in para.split():
                t = (cur + " " + wd).strip()
                if d0.textlength(t, font=f) <= maxw: cur = t
                else: lines.append(cur); cur = wd
            lines.append(cur)
        else:
            lines.append(para)
    lh = int(size * spacing)
    tw = int(max(d0.textlength(l, font=f) for l in lines)) + 2 * stroke + 20
    th = lh * len(lines) + int(size * 0.35) + 2 * stroke
    pad = 40
    im = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = pad + stroke
    for l in lines:
        lw = d.textlength(l, font=f)
        x = pad + (tw - lw) / 2 if align == "center" else pad + stroke
        d.text((x, y), l, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        y += lh
    return add_shadow(im) if shadow else im


def add_shadow(im, r=14, off=8, k=0.55):
    a = im.split()[3].filter(ImageFilter.GaussianBlur(r)).point(lambda v: v * k)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(a)
    base = Image.new("RGBA", im.size, (0, 0, 0, 0)); base.alpha_composite(sh, (0, off)); base.alpha_composite(im)
    return base


def to_np(im):
    a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255.0
    return a[..., :3] * a[..., 3:4], a[..., 3:4]


# ---------------- lớp ----------------
class Ov:
    """Lớp RGBA. pos = tâm (cx, cy). anim vào: pop, slam, slide_l/r/up/down, blur, drop, fade, zoom_in, none.
    ra: fade, shrink, blur, slide_l/r, up, none."""

    def __init__(self, img, t0, t1, pos, anim="pop", out="fade", dur_in=0.36, dur_out=0.28, scale=1.0,
                 behind=False, float_amp=0.0, rot=0.0, z=0, wiggle=0.0, alpha=1.0):
        self.im = img if isinstance(img, Image.Image) else Image.open(img).convert("RGBA")
        if scale != 1.0:
            self.im = self.im.resize((max(1, int(self.im.width * scale)), max(1, int(self.im.height * scale))), Image.LANCZOS)
        self.t0, self.t1, self.pos, self.anim, self.out = t0, t1, pos, anim, out
        self.din, self.dout, self.behind, self.amp, self.rot, self.z, self.wig, self.alpha = \
            dur_in, dur_out, behind, float_amp, rot, z, wiggle, alpha
        self.rgb, self.a = to_np(self.im)
        self._blur: dict = {}

    @property
    def size(self): return self.im.size

    def state(self, t):
        """→ (sx, sy, dx, dy, alpha, blur, rot). Áp 12 nguyên lý chuyển động (docs/EDITOR.md §8):
        lấy đà (anticipation) · nén/giãn (squash & stretch) · đi theo đường cong (arcs) · quá đà rồi bật về (follow through)
        · nhanh dần/chậm dần · nhịp dứt khoát (dur_in ≈ 0,36 s) · chuyển động phụ (lơ lửng, lắc)."""
        if t < self.t0 or t > self.t1: return None
        ti, to = t - self.t0, self.t1 - t
        s, dx, dy, al, bl, r = 1.0, 0.0, 0.0, 1.0, 0, self.rot
        q = 0.0  # >0: giãn dọc/nén ngang; <0: nén dọc/giãn ngang
        k = ti / self.din if self.din > 0 else 1
        a = self.anim
        if k < 2.2:
            if a == "pop":  # bật ra kiểu lò xo, nén/giãn theo nhịp nảy
                s = spring(ti, 7, 1.6) if ti < 1.2 else 1; al = clamp01(k * 2.5)
                q = 0.22 * math.exp(-5.5 * ti) * math.sin(2 * math.pi * 1.6 * ti + 0.6)
            elif a == "bounce":  # rơi xuống, đập đất nén bẹp, nảy lại
                if k < 0.55:
                    e = (k / 0.55) ** 2; dy = -0.28 * H * (1 - e); q = 0.18 * e; al = clamp01(k * 4)
                else:
                    u = (k - 0.55) / 1.1
                    q = -0.28 * math.exp(-4 * u) * math.cos(2 * math.pi * 1.4 * u)
                    dy = -0.03 * H * abs(math.sin(math.pi * clamp01(u * 1.4))) * math.exp(-3 * u)
            elif a == "slam":  # đập mạnh từ to xuống, nén bẹp lúc chạm rồi bật lại
                if k < 0.6:
                    e = ease_out_cubic(k / 0.6); s = 1.9 - 0.9 * e; al = clamp01(k * 4); bl = int(18 * (1 - e))
                else:
                    u = (k - 0.6) / 0.9; q = -0.2 * math.exp(-5 * u) * math.cos(2 * math.pi * 1.2 * u)
            elif a in ("slide_l", "slide_r", "slide_up", "slide_down", "arc_l", "arc_r"):
                sx_ = {"slide_l": -1, "arc_l": -1, "slide_r": 1, "arc_r": 1}.get(a, 0)
                sy_ = {"slide_up": 1, "slide_down": -1}.get(a, 0)
                wind = 0.18  # lấy đà: lùi nhẹ ngược hướng trước khi lao vào
                if k < wind:
                    u = ease_in_out(k / wind); d = 1.0 + 0.04 * u
                    q = 0.06 * u * (1 if sy_ else -1); al = clamp01(k * 6) * 0.6
                else:
                    u = (k - wind) / (1 - wind); e = ease_out_back(min(u, 1.0), 1.4); d = 1 - e
                    speed = (1 - u) if u < 1 else 0.0
                    q = (0.16 * speed if sy_ else -0.16 * speed)  # giãn theo hướng bay
                    if u > 1: q = 0.1 * math.exp(-6 * (u - 1)) * math.sin(2 * math.pi * 2 * (u - 1)) * (1 if sy_ else -1)
                    al = clamp01(u * 3)
                dx = sx_ * 0.65 * W * d; dy = -sy_ * 0.22 * H * d
                if sx_:  # đi theo đường cong: vồng lên giữa đường bay
                    dy += -0.09 * H * math.sin(math.pi * clamp01(1 - d)) * (1 if a.startswith("arc") else 0.45)
                    r += sx_ * 9 * d
            elif a == "blur":
                e = ease_out_cubic(k); bl = int(28 * (1 - e)); al = e; s = 1.12 - 0.12 * e
            elif a == "drop":  # rơi theo đường cong, nén khi chạm
                if k < 0.6:
                    e = (k / 0.6) ** 2; dy = -260 * (1 - e); al = clamp01(k * 4); q = 0.12 * e
                else:
                    u = (k - 0.6) / 0.8; q = -0.22 * math.exp(-5 * u) * math.cos(2 * math.pi * 1.5 * u)
            elif a == "fade":
                al = ease_in_out(k)
            elif a == "zoom_in":
                e = ease_out_back(min(k, 1.0), 1.6); s = 0.4 + 0.6 * e; al = clamp01(k * 2)
        if to < self.dout and self.out != "none":
            k2 = 1 - to / self.dout
            pre = clamp01(k2 / 0.3); post = clamp01((k2 - 0.3) / 0.7)  # lấy đà trước khi ra
            if self.out == "fade": al *= 1 - k2
            elif self.out == "shrink": s *= (1 + 0.08 * math.sin(math.pi * pre)) * (1 - 0.9 * ease_in_out(post)); al *= 1 - post
            elif self.out == "blur": bl = max(bl, int(24 * k2)); al *= 1 - k2; s *= 1 + 0.1 * k2
            elif self.out in ("slide_l", "slide_r"):
                sg = -1 if self.out == "slide_l" else 1
                dx += sg * (-0.03 * W * math.sin(math.pi * pre) + 0.9 * W * post ** 2); q -= 0.14 * post
                dy -= 0.06 * H * math.sin(math.pi * post)
            elif self.out == "up": dy += 0.02 * H * math.sin(math.pi * pre) - 300 * post ** 2; q += 0.12 * post; al *= 1 - post
        if self.amp: dy += self.amp * math.sin(2 * math.pi * 0.45 * t + self.t0)
        if self.wig and ti < 1.0: r += self.wig * math.exp(-4 * ti) * math.sin(2 * math.pi * 3 * ti)
        q = max(-0.35, min(0.35, q))
        return s * (1 - q), s * (1 + q), dx, dy, al * self.alpha, bl, r

    def source(self, t):
        return self.rgb, self.a

    def draw(self, t, canvas):
        st = self.state(t)
        if st is None: return
        sx, sy, dx, dy, al, bl, r = st
        if al <= 0.003 or min(sx, sy) <= 0.02: return
        src_rgb, src_a = self.source(t)
        if bl > 1:
            key = bl // 2 * 2 + 1
            if key not in self._blur or getattr(self, "dynamic", False):
                self._blur[key] = (cv2.GaussianBlur(src_rgb, (0, 0), key / 2.5), cv2.GaussianBlur(src_a, (0, 0), key / 2.5)[..., None])
            src_rgb, src_a = self._blur[key]
        h, w = src_a.shape[:2]
        cx, cy = self.pos[0] + dx, self.pos[1] + dy
        th = math.radians(r); c_, s_ = math.cos(th), math.sin(th)
        # nén/giãn quanh mép dưới khi chạm đất trông tự nhiên hơn → neo ở tâm, bù dịch theo sy
        A = np.array([[c_ * sx, s_ * sy], [-s_ * sx, c_ * sy]])
        off = np.array([cx, cy + (1 - sy) * h * 0.35]) - A @ np.array([w / 2, h / 2])
        M = np.hstack([A, off[:, None]])
        corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]]) @ M.T
        x0, y0 = np.floor(corners.min(0)).astype(int); x1, y1 = np.ceil(corners.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x1 <= x0 or y1 <= y0: return
        M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
        ow, oh = x1 - x0, y1 - y0
        rgbw = cv2.warpAffine(src_rgb, M2, (ow, oh), flags=cv2.INTER_LINEAR, borderValue=0)
        aw = cv2.warpAffine(src_a, M2, (ow, oh), flags=cv2.INTER_LINEAR, borderValue=0)
        if aw.ndim == 2: aw = aw[..., None]
        reg = canvas[y0:y1, x0:x1]
        canvas[y0:y1, x0:x1] = reg * (1 - aw * al) + rgbw * al


class VidOv(Ov):
    """Video chèn (B-roll / quay màn hình) trong khung bo góc, viền màu thương hiệu. box = (w, h) trên khung."""

    def __init__(self, path, t0, t1, pos, box, src_in=0.0, radius=28, border=8, border_color=None, **kw):
        self.path, self.box, self.src_in, self.radius, self.border = path, box, src_in, radius, border
        bc = border_color or C["white"]
        bw, bh = box
        frame = Image.new("RGBA", (bw + 2 * border, bh + 2 * border), (0, 0, 0, 0))
        ImageDraw.Draw(frame).rounded_rectangle([0, 0, bw + 2 * border - 1, bh + 2 * border - 1], radius + border, fill=bc + (255,))
        super().__init__(add_shadow(frame, 20, 10, 0.45), t0, t1, pos, **kw)
        mask = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius, fill=255)
        self.inner = np.asarray(mask).astype(np.float32)[..., None] / 255.0
        self.frame_rgb, self.frame_a = self.rgb.copy(), self.a.copy()
        self.dynamic = True
        self.proc = None; self.last = None; self.fi = -1
        self.is_img = str(path).lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
        if self.is_img:
            im = Image.open(path).convert("RGB")
            sc = max(bw / im.width, bh / im.height)
            im = im.resize((int(im.width * sc + 1), int(im.height * sc + 1)), Image.LANCZOS)
            l, tp = (im.width - bw) // 2, (im.height - bh) // 2
            self.last = np.asarray(im.crop((l, tp, l + bw, tp + bh))).astype(np.float32) / 255.0

    def _frame(self, t):
        if self.is_img: return self.last
        bw, bh = self.box
        if self.proc is None:
            self.proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{self.src_in:.3f}", "-i", str(self.path), "-an",
                                          "-vf", f"scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},fps={FPS}",
                                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        want = int((t - self.t0) * FPS)
        while self.fi < want:
            b = self.proc.stdout.read(bw * bh * 3)
            if len(b) < bw * bh * 3: break
            self.last = np.frombuffer(b, np.uint8).reshape(bh, bw, 3).astype(np.float32) / 255.0; self.fi += 1
        return self.last

    def source(self, t):
        fr = self._frame(t)
        rgb, a = self.frame_rgb.copy(), self.frame_a.copy()
        if fr is not None:
            b = self.border; pad = (rgb.shape[0] - self.box[1] - 2 * b) // 2, (rgb.shape[1] - self.box[0] - 2 * b) // 2
            y0, x0 = pad[0] + b, pad[1] + b
            reg = rgb[y0:y0 + self.box[1], x0:x0 + self.box[0]]
            rgb[y0:y0 + self.box[1], x0:x0 + self.box[0]] = reg * (1 - self.inner) + fr * self.inner
        return rgb, a


class Seg:
    """Đoạn footage. cam: scale0, scale1 (push-in), ax/ay (điểm neo = mặt), shake, x, y,
    punches=[(t_rel, amount, hold)], moves=[(t0, t1, dy, dscale)] (đẩy người xuống khi chia đôi khung)."""

    def __init__(self, src, tin, tout, cam=None, tr="cut", name="", mirror=False):
        self.src, self.tin, self.tout, self.cam, self.tr, self.name, self.mirror = src, tin, tout, cam or {}, tr, name, mirror
        self.dur = tout - tin
        self.masks: list = []  # [(npy, src_a, src_b)]


def cam_matrix(cam, tr, dur):
    s0 = cam.get("scale0", 1.0)
    s = s0 + (cam.get("scale1", s0) - s0) * ease_in_out(tr / max(dur, 0.01))
    for (pt, amt, hold) in cam.get("punches", []):
        if pt - 0.12 <= tr < pt:  # lấy đà: lùi máy rất nhẹ trước cú giật
            s *= 1 - amt * 0.22 * math.sin(math.pi * (tr - pt + 0.12) / 0.12)
        elif tr >= pt:
            if tr - pt < hold: s *= 1 + amt * ease_out_back(min((tr - pt) / 0.14, 1.0), 2.2)  # quá đà rồi về
            else: s *= 1 + amt * (1 - ease_in_out((tr - pt - hold) / 0.35))
    my = 0.0
    for (m0, m1, mdy, mds) in cam.get("moves", []):
        if m0 - 0.5 <= tr <= m1 + 0.5:
            k = ease_in_out((tr - (m0 - 0.45)) / 0.45) if tr < m0 else (1 - ease_in_out((tr - m1) / 0.45) if tr > m1 else 1)
            my += mdy * k; s *= 1 + mds * k
    ax, ay = cam.get("ax", 0.5), cam.get("ay", 0.38)
    sh = cam.get("shake", 0.0)
    dx = sh * (math.sin(tr * 1.3) * 6 + math.sin(tr * 2.9 + 1) * 3)
    dy = sh * (math.sin(tr * 1.7 + 2) * 5 + math.sin(tr * 3.3) * 2)
    rot = sh * 0.25 * math.sin(tr * 0.9)
    M = cv2.getRotationMatrix2D((W * ax, H * ay), rot, s)
    M[0, 2] += dx + cam.get("x", 0); M[1, 2] += dy + cam.get("y", 0) + my
    return M


class Reader:
    def __init__(self, path, tin, n, mirror=False):
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}" + (",hflip" if mirror else "")
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{tin:.3f}", "-i", str(path), "-an", "-frames:v", str(n),
                                   "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None

    def read(self):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: self.last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        return self.last


# ---------------- look ----------------
VIG = GRAIN = LUT = _leak = None


def _init_look():
    global VIG, GRAIN, LUT
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H * 0.45) / (H * 0.62)) ** 2)
    VIG = (1 - 0.42 * np.clip(d - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
    rng = np.random.default_rng(1)
    GRAIN = [cv2.resize(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (W, H))[..., None] for _ in range(6)]
    x1 = np.linspace(0, 1, 256)
    s = np.clip(x1 + 0.18 * (x1 - 0.5) * (1 - abs(2 * x1 - 1)), 0, 1)
    LUT = np.stack([np.clip(s * 1.02 + 0.006, 0, 1), s, np.clip(s * 0.97, 0, 1)], 1).astype(np.float32)


def apply_look(f, fi, grade=True, vignette=True, grain=True):
    if VIG is None: _init_look()
    out = f
    if grade:
        idx = np.clip((f * 255).astype(np.int32), 0, 255)
        out = np.empty_like(f)
        for c in range(3): out[..., c] = LUT[idx[..., c], c]
    if vignette: out = out * VIG
    if grain: out = out + GRAIN[fi % 6] * 0.018
    return out


def light_leak(f, k, side="r"):
    global _leak
    if _leak is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        g1 = np.exp(-(((x - W * 1.0) / (0.48 * W)) ** 2 + ((y - H * 0.3) / (0.47 * H)) ** 2))[..., None]
        g2 = np.exp(-(((x - W * 0.75) / (0.28 * W)) ** 2 + ((y - H * 0.55) / (0.26 * H)) ** 2))[..., None]
        _leak = g1 * np.array(C["hl"], np.float32) / 255 + g2 * np.array(C["accent"], np.float32) / 255 * 0.8
    L = _leak if side == "r" else _leak[:, ::-1]
    return 1 - (1 - f) * (1 - np.clip(L * k, 0, 1))


def motion_blur_x(f, n):
    if n < 2: return f
    return cv2.filter2D(f, -1, np.ones((1, n), np.float32) / n)


def zoom_blur(f, amt):
    if amt < 0.01: return f
    acc = f.copy(); n = 5
    for i in range(1, n):
        M = cv2.getRotationMatrix2D((W / 2, H * 0.42), 0, 1 + amt * i / n)
        acc += cv2.warpAffine(f, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return acc / n


def spin_blur(f, amt, ang):
    """xoay + phóng có nhoè chuyển động (chuyển cảnh spin kiểu điện ảnh)."""
    if amt < 0.01 and abs(ang) < 0.3: return f
    acc = np.zeros_like(f); n = 6
    for i in range(n):
        M = cv2.getRotationMatrix2D((W / 2, H / 2), ang * i / (n - 1), 1 + amt * i / (n - 1))
        acc += cv2.warpAffine(f, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return acc / n


def lens_blur(f, k):
    """mất nét rồi lấy lại nét (rack focus) + quang sai màu nhẹ."""
    if k < 0.02: return f
    r = int(2 + 46 * k) | 1
    b = cv2.GaussianBlur(f, (r, r), 0)
    sh = int(10 * k)
    if sh: b = b.copy(); b[..., 0] = np.roll(b[..., 0], sh, 1); b[..., 2] = np.roll(b[..., 2], -sh, 1)
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + 0.06 * k)
    return cv2.warpAffine(b, M, (W, H), borderMode=cv2.BORDER_REFLECT)


def motion_blur_y(f, n):
    if n < 2: return f
    return cv2.filter2D(f, -1, np.ones((n, 1), np.float32) / n)


def glitch(f, k, seed=0):
    rng = np.random.default_rng(seed)
    o = f.copy(); sh = int(28 * k)
    o[..., 0] = np.roll(f[..., 0], sh, 1); o[..., 2] = np.roll(f[..., 2], -sh, 1)
    for _ in range(int(6 * k)):
        y = int(rng.integers(0, H - 60)); hh = int(rng.integers(10, 60))
        o[y:y + hh] = np.roll(o[y:y + hh], int(rng.integers(-80, 80)), 1)
    return o


# ---------------- phụ đề ----------------
class Captions:
    """cues: [(t0, t1, [(word, wt0, wt1)], keywords:set)]. style: box (hộp tối), bold (chữ to viền màu chính, kiểu TikTok).
    Từ đang được nói → màu nhấn; từ khoá → màu nhấn cả câu. hide: [(t0, t1)] tắt phụ đề (khi có thẻ câu hỏi...)."""

    def __init__(self, cues, y, size=54, style="box", hide=(), karaoke=True, maxw=None):
        self.cues, self.y, self.size, self.style, self.hide, self.karaoke = cues, y, size, style, list(hide), karaoke
        self.maxw = maxw or int(W * 0.84)
        self.cache: dict = {}

    def _layout(self, words, f, d0):
        text = " ".join(words)
        if d0.textlength(text, font=f) <= self.maxw: return [list(range(len(words)))]
        best = None
        for k in range(1, len(words)):
            a, b = d0.textlength(" ".join(words[:k]), font=f), d0.textlength(" ".join(words[k:]), font=f)
            orphan = k < 2 or len(words) - k < 2
            if max(a, b) <= self.maxw and (best is None or abs(a - b) + 400 * orphan < best[0]): best = (abs(a - b) + 400 * orphan, k)
        k = best[1] if best else len(words) // 2
        return [list(range(k)), list(range(k, len(words)))]

    def img(self, i, active):
        key = (i, active)
        if key in self.cache: return self.cache[key]
        _t0, _t1, ws, kw = self.cues[i]
        words = [w for w, *_ in ws]
        bold = self.style == "bold"
        f = font("Black" if bold else "ExtraBold", self.size)
        d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        lines = self._layout(words, f, d0)
        lh = int(self.size * (1.22 if bold else 1.32))
        widths = [d0.textlength(" ".join(words[j] for j in l), font=f) for l in lines]
        stroke = max(3, self.size // 9) if bold else 0
        if bold: widths = [wd + 24 * sum(1 for j in l if words[j].lower().strip(",.?!") in kw) for wd, l in zip(widths, lines)]
        bw = int(max(widths)) + 64 + 2 * stroke; bh = lh * len(lines) + 34
        im = Image.new("RGBA", (bw + 40, bh + 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if not bold: d.rounded_rectangle([20, 20, 20 + bw, 20 + bh], 22, fill=C["dark"] + (205,))
        y = 20 + 17
        for l, lw in zip(lines, widths):
            x = 20 + (bw - lw) / 2
            for j in l:
                w = words[j]
                is_kw = w.lower().strip(",.?!") in kw
                on = (self.karaoke and j == active) or is_kw
                col = C["hl"] if on else C["white"]
                sw, sf = stroke, C.get("cap_stroke", C["main"])
                if bold and is_kw:  # từ khoá: hộp màu chính sau chữ (kiểu highlighter), chữ trắng viền mảnh đỏ đậm
                    tw = d0.textlength(w, font=f); x += 12
                    d.rounded_rectangle([x - 16, y - 2, x + tw + 16, y + self.size * 1.2], 16, fill=C["hl"] + (255,),
                                        outline=(20, 20, 20, 255), width=4)
                    col = tuple(int(v * 0.6) for v in C["main"]) if j != active else C["white"]
                    sw, sf = (0, None) if j != active else (max(2, stroke // 3), tuple(int(v * 0.6) for v in C["main"]))
                d.text((x, y), w, font=f, fill=col, stroke_width=sw, stroke_fill=sf)
                x += d0.textlength(w + " ", font=f) + (12 if bold and is_kw else 0)
            y += lh
        if bold: im = add_shadow(im, 10, 6, 0.5)
        r = (to_np(im), im.size)
        self.cache[key] = r
        return r

    def draw(self, canvas, t):
        for (h0, h1) in self.hide:
            if h0 <= t <= h1: return
        for i, (t0, t1, ws, _kw) in enumerate(self.cues):
            if t0 <= t <= t1:
                active = max([j for j, (_w, a, _b) in enumerate(ws) if a <= t + 0.04] or [0])
                (rgb, a), (w, h) = self.img(i, active)
                k = clamp01((t - t0) / 0.12)
                s = 0.92 + 0.08 * ease_out_back(k)
                M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, s)
                M[0, 2] += W / 2 - w / 2; M[1, 2] += self.y - h / 2
                rg = cv2.warpAffine(rgb, M, (W, H)); aa = cv2.warpAffine(a, M, (W, H))[..., None] * k
                canvas[:] = canvas * (1 - aa) + rg * k
                return


# ---------------- render ----------------
_MC: dict = {}


TR_LEN = {"lens": 0.45, "dip": 0.4, "spin": 0.36, "burn": 0.5, "push": 0.3}  # chuyển cảnh điện ảnh dài hơn chút


def render(segs, overlays, out_path, captions=None, tr_len=0.3, look=None, leaks=(), flashes=(), frames=None, log=print):
    """frames=None → mp4; frames=[chỉ số] → ghi JPG từng frame (xem nhanh)."""
    look = {"grade": True, "vignette": True, "grain": True} if look is None else look
    starts, t = [], 0.0
    for s in segs: starts.append(t); t += s.dur
    total = t
    nframes = int(round(total * FPS))
    enc = None
    if frames is None:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(out_path)],
                               stdin=subprocess.PIPE)
    readers: dict = {}
    behind = [o for o in overlays if o.behind]
    front = sorted([o for o in overlays if not o.behind], key=lambda o: o.z)
    shots = []
    for fi in (range(nframes) if frames is None else frames):
        tt = fi / FPS
        si = max(i for i, st in enumerate(starts) if st <= tt + 1e-6)
        seg = segs[si]; tr = tt - starts[si]
        if frames is not None:
            for r in readers.values(): r.p.kill()
            readers.clear()
        if si not in readers:
            readers[si] = Reader(seg.src, seg.tin + tr, int(math.ceil((seg.dur - tr) * FPS)) + 2, seg.mirror)
            for k in list(readers):
                if k < si: readers[k].p.kill(); del readers[k]
        fr = readers[si].read()
        f = fr.astype(np.float32) / 255.0
        M = cam_matrix(seg.cam, tr, seg.dur)
        f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        act = [o for o in behind if o.t0 <= tt <= o.t1]
        if act:
            st_src = seg.tin + tr; mframe = None
            for (mf, ma, mb) in seg.masks:
                if ma - 0.02 <= st_src <= mb + 0.02:
                    if mf not in _MC: _MC[mf] = np.load(mf, mmap_mode="r")
                    arr = _MC[mf]; mframe = arr[min(max(int(round((st_src - ma) * FPS)), 0), len(arr) - 1)]
            layer = f.copy()
            for o in act: o.draw(tt, layer)
            if mframe is not None:
                m = cv2.resize(mframe.astype(np.float32) / 255.0, (W, H))
                if seg.mirror: m = m[:, ::-1]
                m = cv2.warpAffine(np.ascontiguousarray(m), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                m = np.clip((m - 0.35) / 0.4, 0, 1)[..., None]
                f = layer * (1 - m) + f * m
            else:
                f = layer
        if look: f = apply_look(f, fi, look.get("grade", True), look.get("vignette", True), look.get("grain", True))
        for o in front: o.draw(tt, f)
        if captions is not None: captions.draw(f, tt)
        for (lt0, lt1, side) in leaks:
            if lt0 <= tt <= lt1:
                k = math.sin(math.pi * (tt - lt0) / (lt1 - lt0)); f = light_leak(f, 0.75 * k, side)
        for j in range(1, len(segs)):
            b = starts[j]; kind = segs[j].tr; d = tt - b
            L = TR_LEN.get(kind, tr_len)
            if kind in ("cut", None) or abs(d) > L: continue
            k = 1 - abs(d) / L
            if kind == "whip":
                shift = int((1 if d < 0 else -1) * -1 * ease_in_out(k) ** 2 * 0.24 * W)
                f = np.roll(f, shift, 1); f = motion_blur_x(f, int(1 + 90 * k ** 1.5))
            elif kind == "zoom": f = zoom_blur(f, 0.12 * k ** 1.5)
            elif kind == "flash": f = f + (1 - f) * (k ** 2) * 0.9
            elif kind == "glitch" and k > 0.3: f = glitch(f, k, fi)
            elif kind == "spin": f = spin_blur(f, 0.18 * k ** 1.5, (1 if d < 0 else -1) * 9 * k ** 2)
            elif kind == "lens": f = lens_blur(f, k ** 1.3)
            elif kind == "dip": f = f * (1 - 0.92 * k ** 1.6)
            elif kind == "push":
                shift = int((1 if d < 0 else -1) * -1 * ease_in_out(k) ** 2 * 0.22 * H)
                f = np.roll(f, shift, 0); f = motion_blur_y(f, int(1 + 110 * k ** 1.5))
            elif kind == "burn":  # loé sáng màu thương hiệu + phóng nhẹ (film burn)
                f = zoom_blur(f, 0.06 * k); f = light_leak(f, 0.9 * k ** 1.4, "r" if d < 0 else "l"); f = f + (1 - f) * (k ** 4) * 0.22
        for (ft, fd) in flashes:
            if 0 <= tt - ft <= fd: f = f + (1 - f) * (1 - (tt - ft) / fd) * 0.8
        out = (np.clip(f, 0, 1) * 255).astype(np.uint8)
        if enc is None:
            p = f"{out_path}_{fi:05d}.jpg"
            cv2.imwrite(p, cv2.cvtColor(out, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85]); shots.append(p)
            continue
        enc.stdin.write(out.tobytes())
        if fi % 150 == 0: log(f"frame {fi}/{nframes}")
    if enc is not None:
        enc.stdin.close(); enc.wait()
    for r in readers.values(): r.p.kill()
    for o in overlays:
        if getattr(o, "proc", None): o.proc.kill()
    return starts, total, shots
