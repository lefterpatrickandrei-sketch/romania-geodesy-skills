#!/usr/bin/env python3
"""Inspect an ANCPI .cgxml / .cpxml (or a .cp package / text coordinate inventory) WITHOUT leaking personal data.

What it does
  * identifies the file kind (zip package, ANCPI XML, or plain-text coordinate inventory)
  * lists the tables and row counts, plus FileDescription (version, operation type, export date)
  * rebuilds each immovable's polygon from <Points> (grouped by IMMOVABLEID, ordered by NO)
  * compares the computed area with Land/Parcel MEASUREDAREA and PARCELLEGALAREA
  * flags open or duplicate vertices, self-intersections (if shapely is installed) and odd parcel sums
  * prints coordinate ranges and, with --grid, where each axis order would put the first point
Person data (names, IDCODE/CNP, addresses) is never printed. Only counts are reported.

Usage
  python cgxml_inspect.py FILE [--json report.json] [--grid rom_grid3d_25.09.spg] [--tol-m2 1]
"""
from __future__ import annotations

import argparse
import io
import json
import math
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict

def strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1]


def read_any(path: str):
    raw = open(path, "rb").read()
    if raw[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(raw))
        xmls = [n for n in z.namelist() if n.lower().endswith((".cgxml", ".cpxml", ".xml"))]
        if not xmls:
            sys.exit(f"zip package without XML: {z.namelist()[:10]}")
        return "zip:" + xmls[0], z.read(xmls[0]), z.namelist()
    head = raw[:200].lstrip()
    if head.startswith(b"<") or head.startswith(b"\xef\xbb\xbf<"):
        return "xml", raw, None
    return "text", raw, None


def parse_xml(data: bytes):
    root = ET.fromstring(data)
    tables = defaultdict(list)
    for el in root:
        row = {strip_ns(c.tag): (c.text or "").strip() for c in el if len(c) == 0}
        tables[strip_ns(el.tag)].append(row)
    return strip_ns(root.tag), tables


def num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def shoelace(pts):
    s = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def polygon_checks(pts):
    issues = []
    if len(pts) < 3:
        return ["fewer than 3 points"]
    if pts[0] == pts[-1]:
        pts = pts[:-1]
        issues.append("first point repeated as last (closed ring stored explicitly)")
    dup = sum(1 for a, b in zip(pts, pts[1:]) if math.dist(a, b) < 0.001)
    if dup:
        issues.append(f"{dup} consecutive duplicate vertices")
    try:
        from shapely.geometry import Polygon

        poly = Polygon(pts)
        if not poly.is_valid:
            from shapely.validation import explain_validity

            issues.append("invalid polygon: " + explain_validity(poly))
    except ImportError:
        pass
    return issues


def inspect_xml(data, tol):
    root, t = parse_xml(data)
    rep = {"root": root, "tables": {k: len(v) for k, v in sorted(t.items())}}
    fd = t.get("FileDescription", [{}])[0]
    rep["file"] = {k: fd.get(k) for k in ("FILEVERSION", "OPERATIONTYPE", "EXPORTDATE") if k in fd}
    rep["persons"] = len(t.get("Person", []))

    pts = defaultdict(list)
    xs, ys = [], []
    for p in t.get("Points", []):
        x, y, no = num(p.get("X")), num(p.get("Y")), num(p.get("NO"))
        if x is None or y is None:
            continue
        pts[p.get("IMMOVABLEID")].append((no if no is not None else len(pts[p.get("IMMOVABLEID")]), x, y))
        xs.append(x)
        ys.append(y)
    if xs:
        rep["ranges"] = {"X": [min(xs), max(xs)], "Y": [min(ys), max(ys)]}

    lands = {r.get("LANDID"): r for r in t.get("Land", [])}
    parcels = defaultdict(list)
    for r in t.get("Parcel", []):
        parcels[r.get("LANDID")].append(r)

    imm = []
    for iid, lst in pts.items():
        ring = [(x, y) for _, x, y in sorted(lst)]
        area = shoelace(ring[:-1] if len(ring) > 1 and ring[0] == ring[-1] else ring)
        rec = {"immovable_id": iid, "n_points": len(ring), "area_computed_m2": round(area, 2), "issues": polygon_checks(ring)}
        land = lands.get(iid)
        if land:
            meas, legal = num(land.get("MEASUREDAREA")), num(land.get("PARCELLEGALAREA"))
            rec.update(measured_area=meas, legal_area=legal)
            if meas is not None and abs(area - meas) > tol:
                rec["issues"].append(f"computed {area:.2f} m2 vs MEASUREDAREA {meas:g} (diff {area - meas:+.2f})")
            if meas and legal:
                rec["measured_vs_legal_pct"] = round(100 * (meas - legal) / legal, 2)
            ps = [num(p.get("MEASUREDAREA")) for p in parcels.get(iid, [])]
            if ps and None not in ps and meas is not None and abs(sum(ps) - meas) > tol:
                rec["issues"].append(f"sum of parcel areas {sum(ps):g} != land MEASUREDAREA {meas:g}")
            rec["use_categories"] = sorted({p.get("USECATEGORY") for p in parcels.get(iid, []) if p.get("USECATEGORY")})
            rec["intravilan"] = sorted({p.get("INTRAVILAN") for p in parcels.get(iid, []) if p.get("INTRAVILAN")})
        else:
            rec["note"] = "IMMOVABLEID does not match a LANDID (building or other immovable?)"
        imm.append(rec)
    rep["immovables"] = imm
    missing = [k for k in lands if k not in pts]
    if missing:
        rep["lands_without_points"] = missing
    return rep


def inspect_text(data):
    txt = data.decode("utf-8", errors="replace").splitlines()
    rows = [ln for ln in txt if ln.strip() and not ln.lstrip().startswith((";", "#"))]
    header = rows[0] if rows and re.search(r"[A-Za-z]", rows[0]) else None
    body = rows[1:] if header else rows
    vals = []
    for ln in body:
        parts = re.split(r"[,;\t ]+", ln.strip())
        nums = [num(p) for p in parts]
        if len(nums) >= 3 and nums[1] is not None and nums[2] is not None:
            vals.append(nums[1:3])
    rep = {"kind": "text coordinate inventory", "header": header, "n_points": len(vals)}
    if vals:
        a = [v[0] for v in vals]
        b = [v[1] for v in vals]
        rep["ranges"] = {"col2": [min(a), max(a)], "col3": [min(b), max(b)]}
    rep["axis_hint"] = "Header says X_Nord/Y_Est? Then col2 = North." if header else "No header: axis order unknown"
    return rep


def locate(rep, grid):
    try:
        import numpy as np
        from romgeo.transformations import Transform
    except ImportError:
        return {"error": "romgeo not installed"}
    r = rep.get("ranges")
    if not r:
        return {}
    k1, k2 = list(r)
    a = (r[k1][0] + r[k1][1]) / 2
    b = (r[k2][0] + r[k2][1]) / 2
    t = Transform(filename=grid)
    out = {}
    for label, (e, n) in {f"{k1}=East,{k2}=North": (a, b), f"{k1}=North,{k2}=East": (b, a)}.items():
        lat, lon, h = (np.zeros(1) for _ in range(3))
        t.st70_to_etrs(np.array([e]), np.array([n]), np.array([0.0]), lat, lon, h)
        out[label] = [round(float(lat[0]), 5), round(float(lon[0]), 5)]
    out["note"] = "Pick the order whose lat/lon falls in the file's UAT (SIRSUP/SIRUTA)."
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file")
    p.add_argument("--json")
    p.add_argument("--grid", help="ROMGEO grid, enables axis-order location hint")
    p.add_argument("--tol-m2", type=float, default=1.0, help="area mismatch tolerance in m2 (default 1, MEASUREDAREA is rounded)")
    a = p.parse_args(argv)

    kind, data, members = read_any(a.file)
    rep = inspect_text(data) if kind == "text" else inspect_xml(data, a.tol_m2)
    rep["source_kind"] = kind
    if members:
        rep["package_members"] = members
    if a.grid:
        rep["axis_location"] = locate(rep, a.grid)

    txt = json.dumps(rep, indent=2, ensure_ascii=False, default=str)
    assert not re.search(r'"(FIRSTNAME|LASTNAME|IDCODE)"', txt), "personal field leaked into report"
    if a.json:
        open(a.json, "w", encoding="utf-8").write(txt)
    print(txt)
    bad = sum(len(i.get("issues", [])) for i in rep.get("immovables", []))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
