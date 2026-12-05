#!/usr/bin/env python3
"""ETRS89 <-> Stereo 70 (EPSG:3844) + Black Sea 1975 heights with the official ROMGEO grid.

Thin, auditable wrapper around the CNC `romgeo` package (CC BY-SA 4.0). The grid file is
NOT bundled: download rom_grid3d_<ver>.spg from
https://github.com/cartografie-ro/romgeo-grid/tree/main/grids/latest/

Examples
  python ro_transform.py --grid rom_grid3d_25.09.spg --selftest
  python ro_transform.py --grid G.spg --to st70 --in gnss.csv --out st70.csv --lat lat --lon lon --h h
  python ro_transform.py --grid G.spg --to etrs --in st70.csv --out etrs.csv --n N_X --e E_Y --H H_MN75
  python ro_transform.py --grid G.spg --locate 694481.879 489418.794      # which axis order?
  add --compare-proj to also report the PROJ 7-parameter (EPSG:15994) deviation

Input must be ETRS89 [ETRF2000]. PPP/IGS results (ITRF at the observation epoch, ~1 m off in
2026) go first through ../../ro-gnss-rompos/scripts/ppp_to_etrf2000.py, which can also call
this script directly with --st70 --grid.

Column conventions in the output: N_X (northing, Romanian "X"), E_Y (easting, "Y"),
H_MN75 (normal height, Black Sea 1975), lat/lon in degrees ETRS89, h_ell ellipsoidal.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys

import numpy as np

# Regression fixture produced with ROMGEO grid 25.09 (2025-10-20) on 2026-12-05.
# (lat, lon, h_ell) -> (N_X, E_Y, H_MN75). Used by --selftest; tolerance 1 mm.
FIXTURE_VERSION = "25.09"
FIXTURE = {
    "Bucuresti": ((44.4268, 26.1025, 120.0), (325824.537, 587904.095, 84.423)),
    "Cluj": ((46.7712, 23.6236, 400.0), (586651.370, 395015.474, 359.381)),
    "Constanta": ((44.1598, 28.6348, 40.0), (302089.309, 790822.871, 6.192)),
    "Iasi": ((47.1585, 27.6014, 100.0), (632037.405, 697337.942, 67.601)),
    "Timisoara": ((45.7489, 21.2087, 130.0), (479134.112, 205238.724, 86.928)),
}

# Rough onshore box for Romania (degrees) used only by --locate as a plausibility hint.
RO_BOX = (43.6, 48.3, 20.2, 29.8)


def load(grid: str | None):
    try:
        import romgeo  # noqa: F401
        from romgeo.transformations import Transform
    except ImportError:
        sys.exit("romgeo is not installed: pip install romgeo")
    grid = grid or os.environ.get("ROMGEO_GRID")
    if not grid or not os.path.exists(grid):
        sys.exit("Grid file missing. Pass --grid <rom_grid3d_XX.YY.spg> or set ROMGEO_GRID.")
    t = Transform(filename=grid)
    return t, str(t.grid_version)


def to_st70(t, lat, lon, h):
    lat, lon, h = (np.asarray(a, dtype=float) for a in (lat, lon, h))
    e, n, H = (np.zeros_like(lat) for _ in range(3))
    t.etrs_to_st70(lat, lon, h, e, n, H)
    return n, e, H


def to_etrs(t, n, e, H):
    n, e, H = (np.asarray(a, dtype=float) for a in (n, e, H))
    lat, lon, h = (np.zeros_like(n) for _ in range(3))
    t.st70_to_etrs(e, n, H, lat, lon, h)
    return lat, lon, h


def proj_7p(lat, lon):
    """PROJ default 4258->3844 (EPSG:15994, 7-parameter). Display-grade only."""
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4258", "EPSG:3844", always_xy=True)
    e, n = tr.transform(np.asarray(lon, float), np.asarray(lat, float))
    return np.asarray(n), np.asarray(e)


def selftest(t, version):
    names = list(FIXTURE)
    lat, lon, h = (np.array([FIXTURE[k][0][i] for k in names]) for i in range(3))
    exp = np.array([FIXTURE[k][1] for k in names])
    n, e, H = to_st70(t, lat, lon, h)
    lat2, lon2, h2 = to_etrs(t, n, e, H)
    rt = max(np.max(np.abs(lat2 - lat)) * 111_320, np.max(np.abs(lon2 - lon)) * 78_000, np.max(np.abs(h2 - h)))
    ok = rt < 0.001
    print(f"grid {version}: roundtrip max error {rt * 1000:.3f} mm -> {'OK' if ok else 'FAIL'}")
    if version == FIXTURE_VERSION:
        d = np.max(np.abs(np.column_stack([n, e, H]) - exp))
        reg = d < 0.001
        ok &= reg
        print(f"regression vs fixture {FIXTURE_VERSION}: max diff {d * 1000:.3f} mm -> {'OK' if reg else 'FAIL'}")
    else:
        print(f"note: fixture is for grid {FIXTURE_VERSION}; regression skipped for {version}")
    try:
        pn, pe = proj_7p(lat, lon)
        d2 = np.hypot(pn - n, pe - e)
        print("PROJ 7-parameter vs ROMGEO, horizontal [m]: " + ", ".join(f"{k} {v:.2f}" for k, v in zip(names, d2)))
    except ImportError:
        pass
    return ok


def locate(t, a, b):
    print("Trying both axis orders (H = 0):")
    for label, (n, e) in {"first value = N (X), second = E (Y)": (a, b), "first value = E, second = N": (b, a)}.items():
        lat, lon, _ = to_etrs(t, [n], [e], [0.0])
        inside = RO_BOX[0] <= lat[0] <= RO_BOX[1] and RO_BOX[2] <= lon[0] <= RO_BOX[3]
        print(f"  {label:38s} -> lat {lat[0]:.5f}, lon {lon[0]:.5f} {'(in RO box)' if inside else '(OUTSIDE Romania)'}")
    print("Both can fall inside Romania: confirm against the known UAT/SIRUTA/address.")


def _lines(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [ln for ln in f if not ln.startswith("#")]  # skip provenance comments


def sniff(lines):
    sample = "".join(lines[:50])
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
    except csv.Error:
        return ","


def run_file(t, version, a):
    lines = _lines(a.inp)
    delim = sniff(lines)
    rows = list(csv.DictReader(lines, delimiter=delim))
    if not rows:
        sys.exit("empty input")

    def col(name):
        if name not in rows[0]:
            sys.exit(f"column '{name}' not found; have {list(rows[0])}")
        return [float(r[name].replace(",", ".")) for r in rows]

    if a.to == "st70":
        lat, lon, h = col(a.lat), col(a.lon), col(a.h)
        n, e, H = to_st70(t, lat, lon, h)
        for r, *v in zip(rows, n, e, H):
            r.update(N_X=f"{v[0]:.3f}", E_Y=f"{v[1]:.3f}", H_MN75=f"{v[2]:.3f}")
        if a.compare_proj:
            pn, pe = proj_7p(lat, lon)
            for r, dn, de in zip(rows, pn - n, pe - e):
                r.update(dN_7p=f"{dn:.3f}", dE_7p=f"{de:.3f}")
    else:
        n, e, H = col(a.n), col(a.e), col(a.H)
        lat, lon, h = to_etrs(t, n, e, H)
        for r, *v in zip(rows, lat, lon, h):
            r.update(lat=f"{v[0]:.9f}", lon=f"{v[1]:.9f}", h_ell=f"{v[2]:.3f}")
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        f.write(f"# ROMGEO grid {version}; direction {'ETRS89->Stereo70+MN75' if a.to == 'st70' else 'Stereo70+MN75->ETRS89'}; "
                f"axis N_X=north E_Y=east; source {os.path.basename(a.inp)}\n")
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=delim)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} points -> {a.out} (grid {version})")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--grid", help="ROMGEO .spg grid (or env ROMGEO_GRID)")
    p.add_argument("--selftest", action="store_true")
    p.add_argument("--locate", nargs=2, type=float, metavar=("A", "B"), help="two Stereo70 numbers of unknown order")
    p.add_argument("--to", choices=["st70", "etrs"])
    p.add_argument("--in", dest="inp")
    p.add_argument("--out")
    p.add_argument("--lat", default="lat")
    p.add_argument("--lon", default="lon")
    p.add_argument("--h", default="h", help="ellipsoidal height column (forward, --to st70)")
    p.add_argument("--H", default="H_MN75", help="Black Sea 1975 height column (reverse, --to etrs)")
    p.add_argument("--n", default="N_X")
    p.add_argument("--e", default="E_Y")
    p.add_argument("--compare-proj", action="store_true", help="add PROJ 7-parameter deviation columns")
    a = p.parse_args(argv)
    t, version = load(a.grid)
    if a.selftest:
        sys.exit(0 if selftest(t, version) else 1)
    if a.locate:
        return locate(t, *a.locate)
    if not (a.to and a.inp and a.out):
        p.error("need --selftest, --locate, or --to/--in/--out")
    run_file(t, version, a)


if __name__ == "__main__":
    main()
