#!/usr/bin/env python3
"""Automatic checks for the explainer: STE form of the text + facts + cross-artifact consistency.

  python docs/explainer/checks.py [--grid rom_grid3d_25.09.spg]

STE checks are a SUBSET of ASD-STE100 rules that a script can test. The official STE
dictionary (approved words and meanings) is licensed and is NOT checked here.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FACTS = json.loads((HERE / "facts.json").read_text(encoding="utf-8"))

# ---------------------------------------------------------------- STE subset
MODALS = {"should", "could", "might", "would", "may", "shall"}
NON_STE = {  # common unapproved words -> STE-style alternative
    "ensure": "make sure", "utilize": "use", "perform": "do", "obtain": "get", "provide": "give",
    "require": "need", "requires": "needs", "verify": "make sure / examine", "via": "through",
    "however": "but", "therefore": "thus", "allow": "let", "allows": "lets", "approx": "approximately",
    "easily": "-", "simply": "-", "basically": "-", "very": "-",
}
IRREGULAR_PP = {"done", "made", "given", "shown", "known", "seen", "taken", "written", "built", "sent", "found", "kept", "held", "put", "set", "run", "got", "gotten", "brought"}
BE = {"is", "are", "was", "were", "be", "been", "being"}
ING_OK = {"string", "thing", "nothing", "something", "anything", "during", "bring", "ring", "spring"}
TECH_NAMES = {"positioning"}  # part of the technical name "Precise Point Positioning" (STE permits technical names)


def sentences(md: str):
    """Yield (kind, sentence) from prose and list items of sections 1-5; tables only glossary."""
    body = md.split("## 6.")[0]
    out = []
    for line in body.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("|---") or s.startswith("Writing standard") or s.startswith("Target:") or s.startswith("Each fact"):
            continue
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) >= 2 and cells[0] not in ("Term", "Skill"):
                s = cells[1]
            else:
                continue
        procedural = bool(re.match(r"^\d+\.\s", s))
        s = re.sub(r"^(\d+\.|-)\s+", "", s)
        s = re.sub(r"\[F\d+\]", "", s)
        for part in re.split(r"(?<=[.!?])\s+(?=[A-Z])", s):
            part = part.strip()
            if len(part.split()) >= 2:
                out.append(("procedural" if procedural else "descriptive", part))
    return out


def ste_issues(kind, s):
    words = re.findall(r"[A-Za-zăâîșțĂÂÎȘȚ'’-]+", s)
    lw = [w.lower() for w in words]
    issues = []
    limit = 20 if kind == "procedural" else 25
    if len(words) > limit:
        issues.append(f"length {len(words)} > {limit}")
    if any(w in MODALS for w in lw):
        issues.append("modal verb")
    if re.search(r"\b\w+(n't|'re|'ll|'ve|'d)\b", s):
        issues.append("contraction")
    for w in lw:
        if w in NON_STE:
            issues.append(f"non-STE word '{w}' -> {NON_STE[w]}")
    for a, b in zip(lw, lw[1:]):
        if a in BE and (b.endswith("ed") or b in IRREGULAR_PP) and b not in {"need"}:
            issues.append(f"passive '{a} {b}'")
    ings = [w for w in lw if w.endswith("ing") and len(w) > 4 and w not in ING_OK and w not in TECH_NAMES]
    if ings:
        issues.append(f"-ing form {ings}")
    if kind == "procedural" and re.search(r",\s*(then|and then)\b|\band then\b", s):
        issues.append("more than one instruction")
    return issues


def paragraph_issues(md):
    issues = []
    for para in re.split(r"\n\s*\n", md.split("## 6.")[0]):
        lines = [l for l in para.splitlines() if l.strip() and not l[:1].isspace() and not l.startswith(("|", "#", "-", "1", "2", "3", "4", "5", "6"))]
        n = len(re.findall(r"[.!?](\s|$)", " ".join(lines)))
        if n > 6:
            issues.append(f"paragraph with {n} sentences (> 6)")
    return issues


# ---------------------------------------------------------------- facts
def fact_checks(grid):
    import numpy as np
    import pyproj

    res = {}
    c = pyproj.CRS("EPSG:3844")
    p = c.to_dict()
    res["F1"] = (p.get("proj") == "sterea" and p.get("lat_0") == 46 and p.get("lon_0") == 25 and p.get("k") == 0.99975
                 and p.get("x_0") == 500000 and p.get("y_0") == 500000, str({k: p.get(k) for k in ("proj", "lat_0", "lon_0", "k", "x_0", "y_0")}))
    ax = [(a.abbrev, a.direction) for a in c.axis_info]
    res["F2"] = (ax == [("X", "north"), ("Y", "east")], str(ax))
    op = pyproj.crs.CoordinateOperation.from_epsg(15994)
    from pyproj.transformer import TransformerGroup

    acc = [t.accuracy for t in TransformerGroup("EPSG:4179", "EPSG:4258").transformers if "(4)" in t.description]
    res["F9"] = (len(op.params) == 7 and acc and acc[0] == 3.0, f"{len(op.params)} params, accuracy {acc}")
    t = pyproj.Transformer.from_crs("EPSG:9989", "EPSG:7931", always_xy=True)
    lon, lat, h, _ = t.transform(26.1025, 44.4268, 120.0, 2026.9)
    d = float(np.hypot((lat - 44.4268) * 111_320, (lon - 26.1025) * 111_320 * np.cos(np.radians(44.4268))))
    res["F8"] = (abs(d - 1.06) < 0.02, f"{d:.3f} m")
    skills = [p for p in (REPO / "skills").iterdir() if (p / "SKILL.md").exists()]
    ntests = len(re.findall(r"^def test_|^    def test_", (REPO / "tests/test_skills.py").read_text(), re.M))
    # parametrized frontmatter test counts once per skill
    ntests_collected = ntests - 1 + len(skills)
    res["F13"] = (len(skills) == 5 and ntests_collected == 10, f"{len(skills)} skills, {ntests_collected} collected tests")
    res["F14"] = ("Apache License" in (REPO / "LICENSE").read_text()[:200], "LICENSE header")

    if grid and Path(grid).exists():
        from romgeo.transformations import Transform

        T = Transform(filename=grid)
        res["F4"] = (str(T.grid_version) == "25.09", f"grid {T.grid_version} (release date: manual)")
        pts = [(44.4268, 26.1025, 120.0), (46.7712, 23.6236, 400.0), (44.1598, 28.6348, 40.0), (47.1585, 27.6014, 100.0),
               (45.7489, 21.2087, 130.0), (46.0, 25.0, 500.0), (45.6427, 25.5887, 650.0)]
        la, lo, hh = (np.array([q[i] for q in pts]) for i in range(3))
        e, n, H = (np.zeros_like(la) for _ in range(3))
        T.etrs_to_st70(la, lo, hh, e, n, H)
        tr = pyproj.Transformer.from_crs("EPSG:4258", "EPSG:3844", always_xy=True)
        pe, pn = tr.transform(lo, la)
        dd = np.hypot(np.asarray(pe) - e, np.asarray(pn) - n)
        res["F5"] = (round(dd.min(), 2) == 0.09 and round(dd.max(), 2) == 0.79 and len(pts) == 7, f"min {dd.min():.3f} max {dd.max():.3f} n={len(pts)}")
        z = hh - H
        cities = z[:5]
        res["F6"] = (round(cities.min(), 1) == 32.4 and round(cities.max(), 1) == 43.1, f"{cities.min():.2f} .. {cities.max():.2f} m (5 cities)")
        la2, lo2, h2 = (np.zeros_like(la) for _ in range(3))
        T.st70_to_etrs(e, n, H, la2, lo2, h2)
        rt = max(np.max(np.abs(la2 - la)) * 111_320, np.max(np.abs(lo2 - lo)) * 78_000, np.max(np.abs(h2 - hh))) * 1000
        res["F7"] = (round(rt, 2) == 0.13, f"{rt:.3f} mm")
    for fid, f in FACTS["facts"].items():
        if fid not in res:
            res[fid] = (None, f"{f['check']}: {f.get('source', 'no automatic test')}")
    return res


# ---------------------------------------------------------------- consistency
KEY = {"0.09", "0.79", "32.4", "43.1", "1.06", "0.13", "25.09", "0.99975"}
SUSPECT = re.compile(r"(?<![\w.])\d+\.\d+(?![\w.])")


def consistency():
    files = [HERE / "explainer.md", HERE / "diagram.svg", HERE / "explainer.html", HERE / "video" / "subtitles.srt"]
    rep = {}
    for f in files:
        if not f.exists():
            rep[f.name] = "MISSING"
            continue
        txt = f.read_text(encoding="utf-8")
        if f.suffix == ".srt":
            txt = re.sub(r"\d\d:\d\d:\d\d,\d\d\d", "", txt)
        if f.suffix in (".html", ".svg"):
            txt = re.sub(r"<style.*?</style>|<script.*?</script>", "", txt, flags=re.S)
            txt = re.sub(r"<[^>]+>", " ", txt)
        found = set(SUSPECT.findall(txt))
        allowed = KEY | {"2026.9", "1.0", "2.0", "3.0"}
        odd = sorted(x for x in found if x not in allowed and not re.fullmatch(r"\d+\.\d+\.\d+", x))
        missing = sorted(k for k in ("0.09", "0.79", "32.4", "43.1") if k not in found)
        rep[f.name] = {"unexpected_decimals": odd, "key_values_missing": missing}
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", default=os.environ.get("ROMGEO_GRID"))
    a = ap.parse_args()
    md = (HERE / "explainer.md").read_text(encoding="utf-8")
    sents = sentences(md)
    bad = [(k, s, ste_issues(k, s)) for k, s in sents]
    ok = sum(1 for *_, i in bad if not i)
    pct = 100 * ok / len(sents)
    print(f"STE subset: {ok}/{len(sents)} sentences pass = {pct:.1f} % (target >= 80 %)")
    for k, s, i in bad:
        if i:
            print(f"  ✗ [{k}] {s[:90]}  -> {'; '.join(i)}")
    for p in paragraph_issues(md):
        print("  ✗", p)
    print("\nFacts:")
    unverified = []
    for fid, (res, info) in fact_checks(a.grid).items():
        mark = "✓" if res else ("✗" if res is False else "?")
        print(f"  {mark} {fid}: {FACTS['facts'][fid]['text']}  [{info}]")
        if res is None:
            unverified.append(fid)
        if res is False:
            unverified.append(fid + " (FAILED)")
    print("\nCross-artifact consistency:")
    for f, r in consistency().items():
        print(f"  {f}: {r}")
    print("\nNot verified automatically:", ", ".join(unverified) or "none")
    sys.exit(0 if pct >= 80 and not any("FAILED" in u for u in unverified) else 1)


if __name__ == "__main__":
    main()
