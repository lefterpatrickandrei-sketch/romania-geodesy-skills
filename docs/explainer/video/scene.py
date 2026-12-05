"""Manim scene for the Romania Geodesy Skills explainer (3Blue1Brown style, dark background).
Timing comes from timings.json (written by build_video.py from the narration durations).
Render:  manim render -r 1920,1080 --fps 30 scene.py Explainer
"""
import json
from pathlib import Path

from manim import *

T = json.loads((Path(__file__).parent / "timings.json").read_text())
FONT = "DejaVu Sans"
RED_C, GRN_C, YEL, BLU, GRY = "#ff6b6b", "#7bd88f", "#ffd866", "#78a9ff", "#9aa5b1"
config.background_color = "#0e1117"


def txt(s, size=36, color=WHITE, weight=NORMAL):
    return Text(s, font=FONT, font_size=size, color=color, weight=weight)


class Explainer(Scene):
    def until(self, t):
        """Wait until absolute time t (seconds) on the timeline."""
        if t > self.time:
            self.wait(t - self.time)

    def clear_all(self, rt=0.5):
        if self.mobjects:
            self.play(*[FadeOut(m) for m in self.mobjects], run_time=rt)

    def construct(self):
        s = {x["id"]: x for x in T["segments"]}

        # s1 — title
        self.until(s["s1"]["start"] - 0.4)
        title = txt("One GNSS point  →  one cadastral plan", 46, weight=BOLD).to_edge(UP, buff=0.8)
        sub = txt("Romania · Stereo 70 · Black Sea 1975", 30, GRY).next_to(title, DOWN, buff=0.3)
        plan = Rectangle(width=5, height=2.2, color=BLU).shift(DOWN * 0.2 + LEFT * 1.2)
        lots = VGroup(*[Line(plan.get_top() + RIGHT * x, plan.get_bottom() + RIGHT * x * 0.6, color=BLU, stroke_width=2) for x in (-1.2, 0.4, 1.6)])
        pt = Dot(plan.get_center() + LEFT * 0.4 + UP * 0.2, color=YEL, radius=0.1)
        ok = txt("looks correct", 30, GRN_C).next_to(plan, RIGHT, buff=0.6).shift(UP * 0.35)
        self.play(Write(title), FadeIn(sub, shift=UP * 0.2), run_time=1.6)
        self.play(Create(plan), Create(lots), FadeIn(pt, scale=2), run_time=1.6)
        self.play(FadeIn(ok), run_time=0.6)
        bad = txt("wrong coordinates", 30, RED_C).next_to(ok, DOWN, buff=0.3, aligned_edge=LEFT)
        self.play(FadeIn(bad), pt.animate.set_color(RED_C), run_time=0.8)
        self.until(s["s1"]["end"])
        self.clear_all()

        # s2 — transformation error
        self.until(s["s2"]["start"] - 0.2)
        h = txt("Error 1: the default transformation", 40, RED_C, BOLD).to_edge(UP, buff=0.7)
        plane = NumberPlane(x_range=[-4, 4, 1], y_range=[-2, 2, 1], x_length=8, y_length=4,
                            background_line_style={"stroke_color": "#2b3a4a", "stroke_width": 1}).shift(UP * 0.1)
        good = Dot(plane.c2p(-1, 0), color=GRN_C, radius=0.13)
        gl = txt("ROMGEO (official)", 26, GRN_C).next_to(good, DOWN + LEFT, buff=0.2)
        badd = Dot(plane.c2p(2, 1), color=RED_C, radius=0.13)
        bl = txt("PROJ / QGIS 7-parameter", 26, RED_C).next_to(badd, UP, buff=0.25)
        arr = DoubleArrow(good.get_center(), badd.get_center(), buff=0.18, color=YEL, stroke_width=4)
        al = txt("0.09 m to 0.79 m", 32, YEL, BOLD).next_to(arr, DOWN, buff=0.35).shift(RIGHT * 1.6)
        self.play(FadeIn(h), Create(plane), run_time=1.2)
        self.play(FadeIn(good, scale=2), FadeIn(gl), run_time=0.8)
        self.play(TransformFromCopy(good, badd), FadeIn(bl), run_time=1.2)
        self.play(GrowFromCenter(arr), Write(al), run_time=1.2)
        self.until(s["s2"]["end"])
        self.clear_all()

        # s3 — heights
        self.until(s["s3"]["start"] - 0.2)
        h = txt("Error 2: the height", 40, RED_C, BOLD).to_edge(UP, buff=0.7)
        ell = Line(LEFT * 5.5, RIGHT * 1.5, color=BLU).shift(DOWN * 1.9)
        qg = FunctionGraph(lambda x: 0.12 * np.sin(1.3 * x) - 0.55, x_range=[-5.5, 1.5], color=GRN_C)
        ground = Dot([-1, 1.3, 0], color=YEL, radius=0.12)
        ell_l = txt("ellipsoid (GNSS)", 24, BLU).next_to(ell, RIGHT, buff=0.2)
        qg_l = txt("Black Sea 1975 surface", 24, GRN_C).next_to(qg, RIGHT, buff=0.2)
        xg = -1
        a_zeta = DoubleArrow([xg - 1.2, -1.9, 0], [xg - 1.2, 0.12 * np.sin(1.3 * (xg - 1.2)) - 0.55, 0], buff=0, color=WHITE, stroke_width=3)
        z_l = txt("ζ = 32.4 m to 43.1 m", 30, YEL, BOLD).next_to(a_zeta, LEFT, buff=0.2)
        a_h = Arrow([xg, -1.9, 0], ground.get_center(), buff=0.12, color=RED_C, stroke_width=4)
        h_l = txt("h (GNSS)", 26, RED_C).next_to(a_h, RIGHT, buff=0.15).shift(DOWN * 0.6)
        a_H = Arrow([xg + 0.6, 0.12 * np.sin(1.3 * (xg + 0.6)) - 0.55, 0], [xg + 0.6, 1.3, 0], buff=0.05, color=GRN_C, stroke_width=4)
        H_l = txt("H (plan)", 26, GRN_C).next_to(a_H, RIGHT, buff=0.15)
        grp = VGroup(ell, qg, ground, ell_l, qg_l, a_zeta, z_l, a_h, h_l, a_H, H_l)
        grp.move_to(UP * 0.35 + RIGHT * 0.3)
        h_l.next_to(a_h, LEFT, buff=0.15).shift(UP * 0.9)
        self.play(FadeIn(h), Create(ell), FadeIn(ell_l), run_time=1.0)
        self.play(Create(qg), FadeIn(qg_l), FadeIn(ground, scale=2), run_time=1.2)
        self.play(GrowArrow(a_h), FadeIn(h_l), run_time=0.9)
        self.play(GrowArrow(a_H), FadeIn(H_l), run_time=0.9)
        self.play(GrowFromCenter(a_zeta), Write(z_l), run_time=1.2)
        self.until(s["s3"]["end"])
        self.clear_all()

        # s4 — axes
        self.until(s["s4"]["start"] - 0.2)
        h = txt("Error 3: the axes", 40, RED_C, BOLD).to_edge(UP, buff=0.7)

        def frame(first_up, labels, color, title_s):
            o = ORIGIN
            up = Arrow(o, UP * 2, buff=0, color=color)
            rt = Arrow(o, RIGHT * 2, buff=0, color=color)
            lu = txt(labels[0], 28, color).next_to(up, UP, buff=0.1)
            lr = txt(labels[1], 28, color).next_to(rt, RIGHT, buff=0.1)
            tt = txt(title_s, 28, WHITE).next_to(VGroup(up, rt), DOWN, buff=0.45)
            return VGroup(up, rt, lu, lr, tt)

        st = frame(True, ("X = north", "Y = east"), GRN_C, "Stereo 70 (EPSG:3844)").shift(LEFT * 3.8 + DOWN * 0.6)
        gis = frame(True, ("y = north", "x = east"), BLU, "GIS files").shift(RIGHT * 2.2 + DOWN * 0.6)
        self.play(FadeIn(h), FadeIn(st, shift=UP * 0.2), run_time=1.2)
        self.play(FadeIn(gis, shift=UP * 0.2), run_time=1.0)
        warn = txt("X ≠ x", 46, YEL, BOLD).move_to(UP * 1.6 + LEFT * 0.6)
        self.play(Write(warn), Indicate(st[2], color=YEL), Indicate(gis[3], color=YEL), run_time=1.4)
        self.until(s["s4"]["end"])
        self.clear_all()

        # s5 — correct path
        self.until(s["s5"]["start"] - 0.2)
        h = txt("The correct path", 40, GRN_C, BOLD).to_edge(UP, buff=0.7)
        names = ["ITRF2020", "ETRF2000", "ROMGEO\ngrid 25.09", "Stereo 70 +\nBlack Sea 1975"]
        boxes = VGroup()
        for n in names:
            t = Text(n, font=FONT, font_size=22, color=WHITE, line_spacing=0.8)
            r = RoundedRectangle(width=2.75, height=1.4, corner_radius=0.2, color=GRN_C if n != "ITRF2020" else GRY, fill_opacity=0.12)
            boxes.add(VGroup(r, t.move_to(r)))
        boxes.arrange(RIGHT, buff=0.75).shift(UP * 0.4)
        self.play(FadeIn(h), FadeIn(boxes[0]), run_time=0.9)
        span = max(0.8, (s["s5"]["end"] - self.time - 1.0) / 3)
        for i in range(1, 4):
            a = Arrow(boxes[i - 1].get_right(), boxes[i].get_left(), buff=0.06, color=GRN_C, stroke_width=5, max_tip_length_to_length_ratio=0.35)
            self.play(GrowArrow(a), FadeIn(boxes[i], shift=RIGHT * 0.3), run_time=min(1.2, span))
            self.wait(max(0, span - 1.2))
        self.until(s["s5"]["end"])
        self.clear_all()

        # s6 — checks
        self.until(s["s6"]["start"] - 0.2)
        h = txt("Then the checks", 40, GRN_C, BOLD).to_edge(UP, buff=0.7)
        items = VGroup(
            txt("✓  axis order at a known point", 34, GRN_C),
            txt("✓  two-way error ≈ 0.13 mm", 34, GRN_C),
            txt("✓  provenance: tool + grid version", 34, GRN_C),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.45).shift(UP * 0.3)
        self.play(FadeIn(h), run_time=0.6)
        for it in items:
            self.play(FadeIn(it, shift=RIGHT * 0.3), run_time=0.8)
        self.until(s["s6"]["end"])
        self.clear_all()

        # s7 — end card
        self.until(s["s7"]["start"] - 0.2)
        name = txt("Romania Geodesy Skills", 56, WHITE, BOLD).shift(UP * 0.9)
        url = txt("github.com/lefterpatrickandrei-sketch/romania-geodesy-skills", 26, BLU).next_to(name, DOWN, buff=0.4)
        meta = txt("Apache-2.0  ·  5 skills  ·  10 tests  ·  ROMGEO 25.09", 26, GRY).next_to(url, DOWN, buff=0.3)
        self.play(Write(name), run_time=1.2)
        self.play(FadeIn(url), FadeIn(meta), run_time=0.8)
        self.until(T["total"])
