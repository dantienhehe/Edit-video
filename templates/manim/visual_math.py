"""Visual Math kit — video "thuần hình ảnh" kiểu giải thích toán/khái niệm bằng hình động liên tục
(học từ dạng video visual math: không người, vật thể biến hình thay vì cắt cảnh, màu mã hoá khái niệm,
làm mờ thứ không quan trọng, ô HUD nhỏ ở góc, bộ đếm, phương trình ghép từng vế có màu).

Theo brand guideline: nền trắng + lưới phối cảnh (hoặc giấy ấm), chữ Montserrat, CHỈ màu trong brand kit
(theme do pipeline truyền vào params.theme). Mỗi cảnh dựng đúng VAGENT_DURATION giây (khớp lời dẫn).

Cảnh (scene) và params:
  VMHook       {text, highlight?, kicker?}                         câu hỏi mở đầu, từ khoá đổi màu + gạch chân
  VMChapter    {n, title}                                          thẻ chương (số + tên), chuyển nhẹ
  VMEquation   {terms:[{t, role?}], result?:{t, role?}, note?}     phương trình chữ ghép từng vế, mỗi vế 1 màu vai trò
  VMGridToBars {rows:[..], cols:[..], op: sum|product|max, title?, labels?:{row,col}}
                                                                   bảng mọi khả năng → ô bay thành cột phân phối
  VMBarsMorph  {labels:[..], series:[{name, values:[..]}], unit?, highlight?:[i]}
                                                                   biểu đồ cột biến hình qua từng bộ số, đếm "Bước k"
  VMLoopHeat   {labels:[..], steps:[[..]], highlight?:[i], counter?: "Lượt", hud?: true}
                                                                   vòng khép kín (chu trình) + cột nhiệt mọc ra ngoài từng ô
  VMCompare    {left:{label, count, each, unit?}, right:{...}, result_label?}
                                                                   lượng × giá trị: hàng biểu tượng × đồng xu → cột tổng
  VMRecap      {title?, items:[..]}                                tổng kết, đánh dấu ✓ lần lượt
role = fg | accent | accent2 | accent3 | muted | good | bad (vai màu brand).

Xem thử:  VAGENT_PARAMS='{"rows":[1,2,3,4,5,6],"cols":[1,2,3,4,5,6]}' VAGENT_DURATION=8 manim -ql visual_math.py VMGridToBars
"""
from __future__ import annotations

import json
import math
import os

from manim import *  # noqa: F401,F403

P = json.loads(os.environ.get("VAGENT_PARAMS", "{}"))
DUR = float(os.environ.get("VAGENT_DURATION", "8"))

THEME = {  # mặc định = brand UniGroup; pipeline ghi đè bằng params.theme từ brand kit
    "bg": "#FFFFFF", "grid_line": "#E6EFFF", "bg_warm": "#FFEFDA", "bgStyle": "grid",
    "fg": "#B7192F", "muted": "#316DD3", "accent": "#F60354", "accent2": "#FF9101", "accent3": "#316DD3",
    "good": "#316DD3", "bad": "#F60354", "highlight": "#FFD398", "paper": "#FFFFFF",
    "series": ["#B7192F", "#F60354", "#FF9101", "#316DD3", "#FFB5C0", "#B3CFFF"], "font": "Montserrat",
}
THEME.update(P.get("theme", {}))
config.background_color = THEME["bg_warm"] if THEME.get("bgStyle") == "paper" else THEME["bg"]
if config.pixel_height > config.pixel_width:
    config.frame_width = 8.0
    config.frame_height = 8.0 * config.pixel_height / config.pixel_width
else:
    config.frame_height = 8.0
    config.frame_width = 8.0 * config.pixel_width / config.pixel_height
FONT = THEME["font"]
FW, FH = config.frame_width, config.frame_height
DIM = 0.22  # độ mờ của thứ không còn là trọng tâm


def C(role):
    return THEME.get(role or "fg", role) if isinstance(role, str) else THEME["fg"]


def T(text, size=34, color=None, weight=BOLD, **kw):
    return Text(str(text), font=FONT, font_size=size, color=color or THEME["fg"], weight=weight, **kw)


def fit(m, wfrac=0.9, hfrac=None):
    if m.width > FW * wfrac: m.scale_to_fit_width(FW * wfrac)
    if hfrac and m.height > FH * hfrac: m.scale_to_fit_height(FH * hfrac)
    return m


class VM(Scene):
    """nền brand + giữ cảnh tới hết lời dẫn."""

    def setup(self):
        if THEME.get("bgStyle", "grid") == "grid":
            g = VGroup()
            step = 0.8
            for i in range(-int(FW / step) - 1, int(FW / step) + 2):
                g.add(Line([i * step, -FH / 2 - 1, 0], [i * step, FH / 2 + 1, 0], stroke_width=1.2, color=THEME["grid_line"]))
            for j in range(-int(FH / step) - 1, int(FH / step) + 2):
                g.add(Line([-FW / 2 - 1, j * step, 0], [FW / 2 + 1, j * step, 0], stroke_width=1.2, color=THEME["grid_line"]))
            g.set_z_index(-10)
            self.add(g)

    def hold(self):
        left = DUR - self.renderer.time
        if left > 0.05:
            self.wait(left)

    def budget(self, frac):
        """thời lượng cho một nhịp, tỉ lệ theo độ dài cảnh (cảnh dài thì chuyển động chậm, không dồn rồi đứng)."""
        return max(0.3, DUR * frac)

    def dim(self, *mobs, to=DIM):
        return [m.animate.set_opacity(to) for m in mobs]


# ─────────────────────────── cảnh ───────────────────────────

class VMHook(VM):
    def construct(self):
        text = P.get("text", "Ô nào trên bàn cờ đáng tiền nhất?")
        hl = P.get("highlight", "")
        hl = hl if isinstance(hl, str) else ""
        t = fit(T(text, 52))
        if hl and hl in text:
            t = fit(Text(text, font=FONT, font_size=52, weight=BOLD, color=THEME["fg"], t2c={hl: THEME["accent"]}))
        k = T(P.get("kicker", ""), 28, THEME["muted"]).next_to(t, UP, buff=0.5) if P.get("kicker") else None
        self.play(AddTextLetterByLetter(t, time_per_char=min(0.045, self.budget(0.35) / max(len(text), 1))))
        if k: self.play(FadeIn(k, shift=DOWN * 0.2), run_time=0.5)
        grp = VGroup(t)
        if hl and hl in text:
            idx = len(text[:text.index(hl)].replace(" ", ""))
            part = t[idx:idx + len(hl.replace(" ", ""))]
            u = Underline(part, color=THEME["accent2"], stroke_width=8, buff=0.1)
            self.play(Create(u), run_time=0.6)
            grp.add(u)
        self.wait(self.budget(0.3))
        if k: self.play(FadeOut(k), run_time=0.3)
        self.play(grp.animate.scale(0.6).to_edge(UP, buff=0.6), run_time=0.8)
        self.hold()


class VMChapter(VM):
    def construct(self):
        n = T(P.get("n", 1), 120, THEME["accent"])
        title = fit(T(P.get("title", "Chương"), 46))
        g = VGroup(n, title).arrange(DOWN, buff=0.35)
        bar = Line(LEFT * 1.2, RIGHT * 1.2, color=THEME["accent2"], stroke_width=10).next_to(title, DOWN, buff=0.35)
        self.play(FadeIn(n, scale=1.6), run_time=0.6)
        self.play(Write(title), Create(bar), run_time=0.9)
        self.wait(max(0.3, DUR - 2.4))
        self.play(FadeOut(VGroup(g, bar), shift=UP * 0.4), run_time=0.6)
        self.hold()


class VMEquation(VM):
    def construct(self):
        terms = P.get("terms") or [{"t": "lượng khách", "role": "accent3"}, {"t": "×"}, {"t": "tiền mỗi khách", "role": "accent2"}]
        res = P.get("result")
        mobs = [T(x["t"], 46 if x["t"] not in "×+−-=÷" else 52, C(x.get("role", "fg"))) for x in terms]
        row = fit(VGroup(*mobs).arrange(RIGHT, buff=0.35))
        row.shift(UP * (0.6 if res else 0))
        beat = self.budget(0.5) / max(len(mobs), 1)
        for m in mobs:
            self.play(FadeIn(m, shift=UP * 0.3, scale=0.9), run_time=min(0.8, beat))
        if res:
            r = fit(VGroup(T("=", 52), T(res["t"], 46, C(res.get("role", "accent")))).arrange(RIGHT, buff=0.3))
            r.next_to(row, DOWN, buff=0.7)
            box = SurroundingRectangle(r[1], color=C(res.get("role", "accent")), buff=0.18, corner_radius=0.12, stroke_width=4)
            self.play(Write(r), run_time=0.9)
            self.play(Create(box), run_time=0.5)
        if P.get("note"):
            n = fit(T(P["note"], 26, THEME["muted"], weight=NORMAL)).to_edge(DOWN, buff=0.8)
            self.play(FadeIn(n), run_time=0.5)
        self.hold()


class VMGridToBars(VM):
    def construct(self):
        rows = P.get("rows", [1, 2, 3, 4, 5, 6]); cols = P.get("cols", [1, 2, 3, 4, 5, 6])
        op = P.get("op", "sum")
        f = {"sum": lambda a, b: a + b, "product": lambda a, b: a * b, "max": max}.get(op, lambda a, b: a + b)
        vals = [[f(r, c) for c in cols] for r in rows]
        keys = sorted({v for row in vals for v in row})
        pal = THEME["series"][:4]
        cell = min(0.62, (FH * 0.62) / len(rows), (FW * 0.42) / len(cols))
        grid = VGroup()
        for i, row in enumerate(vals):
            for j, v in enumerate(row):
                sq = Square(cell, stroke_color=THEME["muted"], stroke_width=1.5, fill_color=THEME["paper"], fill_opacity=1)
                lab = T(v, int(cell * 34), THEME["fg"])
                g = VGroup(sq, lab).move_to([j * cell, -i * cell, 0]); g.v = v
                grid.add(g)
        grid.move_to(LEFT * FW * 0.22 + DOWN * 0.2)
        rh = VGroup(*[T(r, int(cell * 36), THEME["accent3"]).next_to(grid[i * len(cols)], LEFT, buff=0.18) for i, r in enumerate(rows)])
        ch = VGroup(*[T(c, int(cell * 36), THEME["accent3"]).next_to(grid[j], UP, buff=0.18) for j, c in enumerate(cols)])
        if P.get("title"):
            self.add(fit(T(P["title"], 34), 0.8).to_edge(UP, buff=0.4))
        self.play(LaggedStart(*[FadeIn(x, scale=0.6) for x in grid], lag_ratio=0.6 / len(grid)), FadeIn(rh), FadeIn(ch), run_time=self.budget(0.18))
        # tô màu theo nhóm giá trị → thấy "đường chéo" cùng tổng
        col = {k: pal[i % len(pal)] for i, k in enumerate(keys)}
        self.play(*[x[0].animate.set_fill(col[x.v], opacity=0.85) for x in grid], *[x[1].animate.set_color(THEME["paper"]) for x in grid],
                  run_time=self.budget(0.1))
        # cột phân phối bên phải: mỗi ô bay vào cột giá trị của nó
        bw = min(0.8, FW * 0.46 / len(keys)); base_y = -FH * 0.36
        x0 = FW * 0.0
        slots = {k: 0 for k in keys}
        moves = []
        for x in grid:
            k = x.v; idx = keys.index(k)
            target = [x0 + idx * bw + bw / 2, base_y + slots[k] * bw * 0.92 + bw * 0.46, 0]
            slots[k] += 1
            moves.append(x.animate.scale(bw * 0.92 / cell).move_to(target))
        axis = VGroup(*[T(k, int(bw * 38), THEME["fg"]).move_to([x0 + i * bw + bw / 2, base_y - 0.35, 0]) for i, k in enumerate(keys)])
        self.play(FadeOut(rh), FadeOut(ch), FadeIn(axis), LaggedStart(*moves, lag_ratio=0.9 / len(moves)), run_time=self.budget(0.3))
        peak = max(slots, key=slots.get)
        top = [x for x in grid if x.v == peak]
        arrow_lab = T(f"{peak}: {slots[peak]}/{len(grid)}", 34, THEME["accent"]).next_to(VGroup(*top), UP, buff=0.3)
        others = [x for x in grid if x.v != peak]
        self.play(*self.dim(*others, to=0.35), FadeIn(arrow_lab, shift=DOWN * 0.2), run_time=0.8)
        self.hold()


class VMBarsMorph(VM):
    def construct(self):
        labels = P.get("labels", ["A", "B", "C", "D", "E"])
        series = P.get("series") or [{"name": "Bước 1", "values": [1, 2, 3, 2, 1]}, {"name": "Bước 2", "values": [2, 3, 2, 3, 2]}]
        hi = set(P.get("highlight", []))
        vmax = max(max(s["values"]) for s in series) or 1
        n = len(labels); bw = min(0.9, FW * 0.78 / n); H = FH * 0.5; base = -FH * 0.28
        x0 = -bw * n / 2

        def bars(vals):
            g = VGroup()
            for i, v in enumerate(vals):
                h = max(0.02, H * v / vmax)
                r = Rectangle(width=bw * 0.78, height=h, stroke_width=0, fill_opacity=1,
                              fill_color=THEME["accent"] if i in hi else THEME["accent3"])
                r.move_to([x0 + i * bw + bw / 2, base + h / 2, 0])
                g.add(r)
            return g
        axis = Line([x0 - 0.1, base, 0], [x0 + n * bw + 0.1, base, 0], color=THEME["muted"], stroke_width=3)
        labs = VGroup(*[fit(T(l, int(min(28, bw * 40)), THEME["fg"]), 1).move_to([x0 + i * bw + bw / 2, base - 0.35, 0]) for i, l in enumerate(labels)])
        cur = bars(series[0]["values"])
        name = T(series[0].get("name", ""), 34, THEME["fg"]).to_corner(UL, buff=0.6)
        self.play(Create(axis), FadeIn(labs), LaggedStart(*[GrowFromEdge(b, DOWN) for b in cur], lag_ratio=0.08), Write(name), run_time=self.budget(0.15))
        per = self.budget(0.7) / max(1, len(series) - 1)
        for s in series[1:]:
            nb = bars(s["values"])
            nn = T(s.get("name", ""), 34, THEME["fg"]).to_corner(UL, buff=0.6)
            self.play(Transform(cur, nb), Transform(name, nn), run_time=min(1.4, per * 0.7))
            self.wait(max(0.0, per * 0.3))
        if P.get("unit"):
            self.play(FadeIn(T(P["unit"], 24, THEME["muted"], weight=NORMAL).to_corner(DR, buff=0.5)), run_time=0.4)
        self.hold()


class VMLoopHeat(VM):
    def construct(self):
        labels = P.get("labels") or [f"{i + 1}" for i in range(16)]
        steps = P.get("steps") or [[1 if i == 0 else 0 for i in range(len(labels))], [1] * len(labels)]
        if len(labels) != len(steps[0]):  # nhãn thiếu/thừa → đánh số theo số liệu
            labels = (list(labels) + [str(i + 1) for i in range(len(labels), len(steps[0]))])[:len(steps[0])]
        hi = set(P.get("highlight", []))
        n = len(labels); side = n // 4 + (1 if n % 4 else 0)
        S = min(FH * 0.42, FW * 0.4); c = S / side
        # toạ độ ô theo vòng: cạnh dưới (phải→trái), trái (dưới→trên), trên (trái→phải), phải (trên→dưới) — như bàn cờ
        pos, out = [], []
        for i in range(n):
            k, r = divmod(i, side)
            if k == 0: p, o = [S / 2 - r * c, -S / 2, 0], DOWN
            elif k == 1: p, o = [-S / 2, -S / 2 + r * c, 0], LEFT
            elif k == 2: p, o = [-S / 2 + r * c, S / 2, 0], UP
            else: p, o = [S / 2, S / 2 - r * c, 0], RIGHT
            pos.append(np.array(p)); out.append(o)
        cells = VGroup()
        for i, l in enumerate(labels):
            sq = Square(c * 0.94, stroke_color=THEME["muted"], stroke_width=1.5, fill_color=THEME["paper"], fill_opacity=1)
            t = fit(T(l, int(c * 26), THEME["fg"]), 1)
            if t.width > c * 0.8: t.scale_to_fit_width(c * 0.8)
            cells.add(VGroup(sq, t).move_to(pos[i]))
        board = VGroup(cells)
        vmax = max(max(s) for s in steps) or 1
        maxlen = c * 1.25

        def heat(vals):
            g = VGroup()
            for i, v in enumerate(vals):
                h = max(0.01, maxlen * v / vmax)
                col = THEME["accent"] if i in hi else THEME["series"][0 if v >= 0.66 * vmax else (2 if v >= 0.33 * vmax else 3)]
                horiz = out[i][0] != 0
                r = Rectangle(width=h if horiz else c * 0.7, height=c * 0.7 if horiz else h, stroke_width=0, fill_color=col, fill_opacity=0.95)
                r.next_to(cells[i], out[i], buff=0.08)
                g.add(r)
            return g
        self.play(LaggedStart(*[FadeIn(x, scale=0.7) for x in cells], lag_ratio=0.5 / n), run_time=self.budget(0.12))
        cur = heat(steps[0])
        counter_name = P.get("counter", "Lượt")
        cnt = T(f"{counter_name} 1", 34, THEME["fg"]).to_corner(UL, buff=0.6)
        self.play(FadeIn(cur), Write(cnt), run_time=0.6)
        hud = None
        per = self.budget(0.6) / max(1, len(steps) - 1)
        for k, s in enumerate(steps[1:], start=2):
            nb = heat(s)
            nc = T(f"{counter_name} {k}", 34, THEME["fg"]).to_corner(UL, buff=0.6)
            self.play(Transform(cur, nb), Transform(cnt, nc), run_time=min(1.2, per * 0.75))
            self.wait(max(0.0, per * 0.25))
        if P.get("hud", True):  # ô HUD nhỏ góc phải: phân phối cuối dạng cột
            vals = steps[-1]; bw = 0.12
            mini = VGroup(*[Rectangle(width=bw, height=max(0.02, 0.9 * v / vmax), stroke_width=0, fill_color=THEME["accent2"], fill_opacity=1)
                            for v in vals]).arrange(RIGHT, buff=0.02, aligned_edge=DOWN)
            frame = SurroundingRectangle(mini, color=THEME["accent2"], buff=0.15, corner_radius=0.1, stroke_width=3)
            hud = VGroup(frame, mini).to_corner(UR, buff=0.5).shift(DOWN * 1.0)  # chừa góc phải trên cho logo thương hiệu
            self.play(FadeIn(hud, shift=LEFT * 0.3), run_time=0.5)
        if hi:  # trọng tâm: làm mờ phần còn lại, ô quan trọng sáng lên
            others = [cells[i] for i in range(n) if i not in hi]
            self.play(*self.dim(*others, to=0.3), *[cells[i][0].animate.set_stroke(THEME["accent"], 6) for i in hi], run_time=0.8)
        if P.get("caption"):
            cap = fit(T(P["caption"], 30, THEME["accent"]), 0.8).to_edge(DOWN, buff=0.25)
            self.play(Write(cap), run_time=0.7)
        self.hold()


class VMCompare(VM):
    def construct(self):
        L = P.get("left") or {"label": "Trà đá", "count": 9, "each": 1, "unit": "k"}
        R = P.get("right") or {"label": "Nhà hàng", "count": 2, "each": 5, "unit": "k"}

        def side(d, role, x):
            lab = T(d["label"], 36, C(role))
            ppl = VGroup(*[Dot(radius=0.11, color=C(role)) for _ in range(int(d["count"]))]).arrange_in_grid(cols=min(6, int(d["count"])), buff=0.12)
            coin = VGroup(Circle(0.22, color=THEME["accent2"], fill_opacity=1, stroke_width=0), T(d["each"], 22, THEME["paper"]))
            g = VGroup(lab, ppl, coin).arrange(DOWN, buff=0.35).move_to([x, FH * 0.12, 0])
            return g
        a = side(L, "accent3", -FW * 0.25); b = side(R, "accent2", FW * 0.25)
        self.play(FadeIn(a[0], shift=DOWN * .2), FadeIn(b[0], shift=DOWN * .2), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(d, scale=0.3) for d in a[1]], lag_ratio=0.1), LaggedStart(*[FadeIn(d, scale=0.3) for d in b[1]], lag_ratio=0.2),
                  run_time=self.budget(0.15))
        self.play(FadeIn(a[2], scale=1.5), FadeIn(b[2], scale=1.5), run_time=0.6)
        ta, tb = L["count"] * L["each"], R["count"] * R["each"]
        top = max(ta, tb) or 1; base = -FH * 0.42; Hh = FH * 0.3
        ra = Rectangle(width=1.0, height=max(0.05, Hh * ta / top), fill_color=C("accent3"), fill_opacity=1, stroke_width=0)
        rb = Rectangle(width=1.0, height=max(0.05, Hh * tb / top), fill_color=C("accent2"), fill_opacity=1, stroke_width=0)
        ra.move_to([-FW * 0.25, base + ra.height / 2, 0]); rb.move_to([FW * 0.25, base + rb.height / 2, 0])
        u = L.get("unit", "")
        la = T(f"{L['count']} × {L['each']} = {ta}{u}", 30, C("accent3")).next_to(ra, UP, buff=0.15)
        lb = T(f"{R['count']} × {R['each']} = {tb}{u}", 30, C("accent2")).next_to(rb, UP, buff=0.15)
        self.play(ReplacementTransform(a[1].copy(), ra), ReplacementTransform(b[1].copy(), rb), run_time=self.budget(0.15))
        self.play(Write(la), Write(lb), run_time=0.8)
        win = ra if ta >= tb else rb
        self.play(Indicate(win, color=THEME["accent"], scale_factor=1.08), run_time=0.8)
        if P.get("result_label"):
            self.play(FadeIn(fit(T(P["result_label"], 30, THEME["fg"]), 0.8).to_edge(DOWN, buff=0.35)), run_time=0.5)
        self.hold()


class VMRecap(VM):
    def construct(self):
        items = P.get("items", ["Ý 1", "Ý 2", "Ý 3"])
        title = T(P.get("title", "Tóm lại"), 44, THEME["accent"]).to_edge(UP, buff=0.7)
        rows = VGroup()
        for i, it in enumerate(items):
            box = RoundedRectangle(corner_radius=0.08, width=0.45, height=0.45, stroke_color=THEME["muted"], stroke_width=3)
            t = T(it, 32, THEME["fg"], weight=NORMAL)
            rows.add(VGroup(box, t).arrange(RIGHT, buff=0.3))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.45).next_to(title, DOWN, buff=0.7)
        fit(rows, 0.86, 0.7)
        self.play(Write(title), run_time=0.6)
        per = self.budget(0.7) / max(1, len(items))
        for r in rows:
            chk = Text("✓", font=FONT, font_size=34, color=THEME["accent3"], weight=BOLD).move_to(r[0])
            self.play(FadeIn(r, shift=RIGHT * 0.3), run_time=min(0.6, per * 0.5))
            self.play(Write(chk), r[0].animate.set_stroke(THEME["accent3"]), run_time=min(0.5, per * 0.3))
        self.hold()
