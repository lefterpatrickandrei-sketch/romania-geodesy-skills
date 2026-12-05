#!/usr/bin/env python3
"""Generate diagram.svg (wrong path left, correct path right, legend). Values come from facts.json."""
from pathlib import Path

OUT = Path(__file__).with_name("diagram.svg")
W, H = 1200, 880
RED, RED_BG = "#c62828", "#fdecea"
GRN, GRN_BG = "#2e7d32", "#e8f5e9"
GRY, GRY_BG = "#455a64", "#eceff1"
INK = "#1f2933"

WRONG = [
    ("io", "GNSS point", "PPP result in ITRF2020, epoch 2026.9"),
    ("err", "Used as ETRS89 directly", "error ≈ 1.06 m (București)"),
    ("err", "to_crs(3844): 7-parameter default", "0.09 m to 0.79 m from ROMGEO"),
    ("err", "Height = GNSS ellipsoidal height", "32.4 m to 43.1 m too high"),
    ("err", "GIS x written as Romanian X", "north and east interchanged"),
    ("bad", "Cadastral plan", "looks correct, fails reception"),
]
RIGHT = [
    ("io", "GNSS point", "PPP result in ITRF2020, epoch 2026.9"),
    ("ok", "ITRF2020 → ETRF2000 (ETRS89)", "ro-gnss-rompos"),
    ("ok", "ROMGEO, grid 25.09", "official CNC transformation"),
    ("ok", "Stereo 70 + Black Sea 1975 height", "N, E and H from one calculation"),
    ("chk", "Checks", "axis order at a known point; two-way error ≈ 0.13 mm"),
    ("good", "Cadastral plan + provenance", "tool, grid version, control results"),
]
STY = {
    "io": (GRY, GRY_BG, False), "err": (RED, RED_BG, False), "bad": (RED, "#ffffff", False),
    "ok": (GRN, GRN_BG, False), "chk": (GRN, "#ffffff", True), "good": (GRN, "#ffffff", False),
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def column(x0, title, color, steps, mark):
    bw, bh, gap, y0 = 500, 82, 26, 150
    out = [f'<text x="{x0 + bw / 2}" y="112" text-anchor="middle" class="h2" fill="{color}">{esc(title)}</text>']
    for i, (kind, a, b) in enumerate(steps):
        stroke, fill, dashed = STY[kind]
        y = y0 + i * (bh + gap)
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        width = 3 if kind in ("bad", "good") else 2
        out.append(f'<rect x="{x0}" y="{y}" width="{bw}" height="{bh}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{dash}/>')
        icon = {"err": "✗", "bad": "✗", "ok": "✓", "chk": "✓", "good": "✓", "io": "●"}[kind]
        out.append(f'<text x="{x0 + 26}" y="{y + 50}" text-anchor="middle" class="icon" fill="{stroke}">{icon}</text>')
        out.append(f'<text x="{x0 + 52}" y="{y + 35}" class="b">{esc(a)}</text>')
        out.append(f'<text x="{x0 + 52}" y="{y + 62}" class="s" fill="{stroke if kind != "io" else GRY}">{esc(b)}</text>')
        if i < len(steps) - 1:
            ax = x0 + bw / 2
            out.append(f'<line x1="{ax}" y1="{y + bh + 2}" x2="{ax}" y2="{y + bh + gap - 6}" stroke="{INK}" stroke-width="2" marker-end="url(#arr)"/>')
    return "\n".join(out)


svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"
 aria-labelledby="t d" font-family="DejaVu Sans, Segoe UI, Helvetica, Arial, sans-serif">
<title id="t">Romanian GNSS point to cadastral plan: wrong path and correct path</title>
<desc id="d">Left: a generic agent makes three errors (frame, transformation, height) and swaps axes. Right: the agent with romania-geodesy-skills uses ETRF2000, ROMGEO grid 25.09, Black Sea 1975 heights and checks.</desc>
<defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>
<style>.h1{{font-size:28px;font-weight:700;fill:{INK}}} .h2{{font-size:22px;font-weight:700}} .b{{font-size:19px;font-weight:700;fill:{INK}}} .s{{font-size:15.5px}} .icon{{font-size:26px;font-weight:700}} .lg{{font-size:15px;fill:{INK}}}</style></defs>
<rect width="{W}" height="{H}" fill="#ffffff"/>
<text x="{W / 2}" y="52" text-anchor="middle" class="h1">One GNSS point → one cadastral plan in Romania</text>
<line x1="{W / 2}" y1="90" x2="{W / 2}" y2="800" stroke="#cfd8dc" stroke-width="2"/>
{column(50, "WRONG: generic AI agent", RED, WRONG, "✗")}
{column(650, "CORRECT: agent + romania-geodesy-skills", GRN, RIGHT, "✓")}
<rect x="40" y="{H - 62}" width="{W - 80}" height="44" rx="8" fill="#fafafa" stroke="#e0e0e0"/>
<g transform="translate(60,{H - 32})">
  <rect x="0" y="-16" width="18" height="18" rx="4" fill="{GRY_BG}" stroke="{GRY}" stroke-width="2"/><text x="26" y="-2" class="lg">input / output</text>
  <rect x="170" y="-16" width="18" height="18" rx="4" fill="{RED_BG}" stroke="{RED}" stroke-width="2"/><text x="196" y="-2" class="lg">error, with its size</text>
  <rect x="370" y="-16" width="18" height="18" rx="4" fill="{GRN_BG}" stroke="{GRN}" stroke-width="2"/><text x="396" y="-2" class="lg">correct step</text>
  <rect x="530" y="-16" width="18" height="18" rx="4" fill="#fff" stroke="{GRN}" stroke-width="2" stroke-dasharray="5 4"/><text x="556" y="-2" class="lg">automatic check</text>
  <text x="1060" y="-2" text-anchor="end" class="lg">ROMGEO 25.09 · PROJ 9.8.1 · 2026-12-05</text>
</g>
</svg>'''
OUT.write_text(svg, encoding="utf-8")
print("wrote", OUT)
