"""Manim lecture kit — parameterised scenes for lecture / explainer videos.

The pipeline sets:
  VAGENT_PARAMS   JSON dict with the scene's params
  VAGENT_DURATION seconds the scene must last (narration length)
Every scene animates in, then holds until the narration ends.

Run by hand for a preview:
  VAGENT_PARAMS='{"title":"Xin chào"}' VAGENT_DURATION=5 manim -ql lecture_kit.py TitleCard
"""
from __future__ import annotations

import json
import os

from manim import *  # noqa: F401,F403

P = json.loads(os.environ.get("VAGENT_PARAMS", "{}"))
DUR = float(os.environ.get("VAGENT_DURATION", "6"))

# ---- Theme (override per project with params.theme) ----
THEME = {
    "bg": "#0F172A", "fg": "#F8FAFC", "muted": "#94A3B8",
    "accent": "#38BDF8", "accent2": "#F59E0B", "good": "#22C55E", "bad": "#EF4444",
    "font": "Be Vietnam Pro",
}
THEME.update(P.get("theme", {}))
config.background_color = THEME["bg"]
# Portrait output (9:16, 4:5): keep the frame 8 units wide so text keeps a readable size.
if config.pixel_height > config.pixel_width:
    config.frame_width = 8.0
    config.frame_height = 8.0 * config.pixel_height / config.pixel_width
else:
    config.frame_height = 8.0
    config.frame_width = 8.0 * config.pixel_width / config.pixel_height
FONT = THEME["font"]


def T(text, size=36, color=None, weight=NORMAL, **kw):
    return Text(text, font=FONT, font_size=size, color=color or THEME["fg"], weight=weight, **kw)


def fit_width(m, frac=0.86):
    if m.width > config.frame_width * frac:
        m.scale_to_fit_width(config.frame_width * frac)
    return m


class Base(Scene):
    def hold(self):
        left = DUR - self.renderer.time
        if left > 0.05:
            self.wait(left)

    def header(self, text):
        h = fit_width(T(text, 44, weight=BOLD)).to_corner(UL, buff=0.7)
        bar = Rectangle(width=1.2, height=0.08, fill_color=THEME["accent"], fill_opacity=1, stroke_width=0)
        bar.next_to(h, DOWN, buff=0.2).align_to(h, LEFT)
        self.play(FadeIn(h, shift=DOWN * 0.2), GrowFromEdge(bar, LEFT), run_time=0.8)
        return VGroup(h, bar)


class TitleCard(Base):
    """params: title, subtitle?, kicker?"""
    def construct(self):
        g = VGroup()
        if P.get("kicker"):
            g.add(T(P["kicker"].upper(), 26, THEME["accent"], weight=BOLD))
        g.add(fit_width(T(P.get("title", "Tiêu đề"), 72, weight=BOLD)))
        if P.get("subtitle"):
            g.add(fit_width(T(P["subtitle"], 34, THEME["muted"])))
        g.arrange(DOWN, buff=0.4)
        line = Line(LEFT * 2, RIGHT * 2, color=THEME["accent"], stroke_width=6).next_to(g, DOWN, buff=0.5)
        self.play(LaggedStart(*[FadeIn(m, shift=UP * 0.3) for m in g], lag_ratio=0.25), run_time=1.4)
        self.play(Create(line), run_time=0.6)
        self.hold()


class Bullets(Base):
    """params: title, items[list], (reveal timing spread over duration)"""
    def construct(self):
        self.header(P.get("title", ""))
        items = P.get("items", [])
        rows = VGroup()
        for i, it in enumerate(items):
            dot = Circle(radius=0.22, fill_color=THEME["accent"], fill_opacity=1, stroke_width=0)
            num = T(str(i + 1), 22, THEME["bg"], weight=BOLD).move_to(dot)
            txt = T(it, 34)
            row = VGroup(VGroup(dot, num), txt).arrange(RIGHT, buff=0.35)
            rows.add(row)
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.55)
        fit_width(rows, 0.82).move_to(DOWN * 0.4)
        gap = max((DUR - 1.5) / max(len(rows), 1) - 0.6, 0.1)
        for r in rows:
            self.play(FadeIn(r, shift=RIGHT * 0.4), run_time=0.6)
            self.wait(gap)
        self.hold()


class Formula(Base):
    """params: title?, latex, note?  (needs LaTeX installed)"""
    def construct(self):
        if P.get("title"):
            self.header(P["title"])
        eq = MathTex(P.get("latex", r"E = mc^2"), color=THEME["fg"]).scale(1.8)
        fit_width(eq)
        self.play(Write(eq), run_time=min(2.5, DUR * 0.4))
        box = SurroundingRectangle(eq, color=THEME["accent2"], buff=0.3, corner_radius=0.15)
        self.play(Create(box), run_time=0.6)
        if P.get("note"):
            n = fit_width(T(P["note"], 30, THEME["muted"])).next_to(box, DOWN, buff=0.5)
            self.play(FadeIn(n, shift=UP * 0.2))
        self.hold()


class Process(Base):
    """params: title, steps[list]  -> boxes connected by arrows"""
    def construct(self):
        self.header(P.get("title", ""))
        steps = P.get("steps", [])
        vertical = config.frame_height > config.frame_width
        boxes = VGroup()
        for s in steps:
            t = T(s, 28, weight=MEDIUM)
            b = RoundedRectangle(width=max(t.width + 0.6, 2.6), height=t.height + 0.8, corner_radius=0.2,
                                 stroke_color=THEME["accent"], fill_color=THEME["accent"], fill_opacity=0.12)
            boxes.add(VGroup(b, t.move_to(b)))
        boxes.arrange(DOWN if vertical else RIGHT, buff=0.8)
        fit_width(boxes, 0.9).move_to(DOWN * 0.3)
        gap = max((DUR - 1.5) / max(len(boxes), 1) - 0.8, 0.1)
        for i, bx in enumerate(boxes):
            anims = [FadeIn(bx, scale=0.9)]
            if i:
                a, b = boxes[i - 1], bx
                arrow = Arrow(a.get_bottom() if vertical else a.get_right(), b.get_top() if vertical else b.get_left(),
                              buff=0.1, color=THEME["muted"], stroke_width=4)
                anims.insert(0, GrowArrow(arrow))
            self.play(*anims, run_time=0.8)
            self.wait(gap)
        self.hold()


class BarChart_(Base):
    """params: title, labels[list], values[list], unit?"""
    def construct(self):
        self.header(P.get("title", ""))
        labels, vals = P.get("labels", []), P.get("values", [])
        unit = P.get("unit", "")
        vmax = max(vals) if vals else 1
        maxh = config.frame_height * 0.5
        n = max(len(vals), 1)
        w = min(1.4, config.frame_width * 0.7 / n)
        bars, texts = VGroup(), VGroup()
        for i, (lab, v) in enumerate(zip(labels, vals)):
            col = THEME["accent2"] if v == vmax else THEME["accent"]
            r = Rectangle(width=w, height=max(maxh * v / vmax, 0.02), fill_color=col, fill_opacity=1, stroke_width=0)
            bars.add(r)
        bars.arrange(RIGHT, buff=w * 0.5, aligned_edge=DOWN).move_to(DOWN * 0.6)
        for r, lab, v in zip(bars, labels, vals):
            texts.add(T(lab, 24, THEME["muted"]).next_to(r, DOWN, buff=0.2))
            texts.add(T(f"{v:g}{unit}", 26, weight=BOLD).next_to(r, UP, buff=0.15))
        base = Line(bars.get_corner(DL) + LEFT * 0.3, bars.get_corner(DR) + RIGHT * 0.3, color=THEME["muted"])
        self.play(Create(base), run_time=0.4)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.2), run_time=1.5)
        self.play(FadeIn(texts), run_time=0.5)
        self.hold()


class Compare(Base):
    """params: title, left{title, items}, right{title, items}"""
    def construct(self):
        self.header(P.get("title", ""))
        cols = VGroup()
        for side, col in (("left", THEME["bad"]), ("right", THEME["good"])):
            d = P.get(side, {})
            head = T(d.get("title", side), 34, col, weight=BOLD)
            items = VGroup(*[T("• " + x, 28) for x in d.get("items", [])]).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
            body = VGroup(head, items).arrange(DOWN, aligned_edge=LEFT, buff=0.45)
            frame = SurroundingRectangle(body, color=col, buff=0.4, corner_radius=0.2)
            cols.add(VGroup(frame, body))
        cols.arrange(RIGHT if config.frame_width > config.frame_height else DOWN, buff=0.6)
        fit_width(cols, 0.92).move_to(DOWN * 0.4)
        self.play(FadeIn(cols[0], shift=RIGHT * 0.3), run_time=0.8)
        self.wait(max(DUR * 0.35 - 1.6, 0.1))
        self.play(FadeIn(cols[1], shift=LEFT * 0.3), run_time=0.8)
        self.hold()


class Quote(Base):
    """params: text, author?"""
    def construct(self):
        q = fit_width(T("“", 160, THEME["accent"]), 0.2).to_edge(UP, buff=1.0)
        body = fit_width(Paragraph(*self._wrap(P.get("text", ""), 32), font=FONT, font_size=40,
                                   color=THEME["fg"], alignment="center", line_spacing=1.2), 0.82)
        g = VGroup(q, body).arrange(DOWN, buff=0.3)
        self.play(FadeIn(q), Write(body), run_time=min(2.5, DUR * 0.5))
        if P.get("author"):
            a = T("— " + P["author"], 28, THEME["muted"]).next_to(g, DOWN, buff=0.5)
            self.play(FadeIn(a))
        self.hold()

    @staticmethod
    def _wrap(text, n):
        words, lines, cur = text.split(), [], ""
        for w in words:
            if len(cur) + len(w) + 1 > n and cur:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        return lines + ([cur] if cur else [])
