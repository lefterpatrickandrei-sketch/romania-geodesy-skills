#!/usr/bin/env python3
"""PPP / IGS results (ITRF at the observation epoch) -> ETRS89-ROU [ETRF2000], optionally -> Stereo 70 + MN75.

PPP services (PRIDE PPP-AR, CSRS-PPP, other IGS-based tools) deliver coordinates in ITRF/IGS
at the epoch of observation. ROMPOS, ROMGEO and every Romanian deliverable expect ETRS89 in
the ETRF2000 realization. In 2026 the two differ by about 1 m in Romania, and the gap grows
by ~2.5 cm per year. This script applies the EUREF 14-parameter Helmert transformation
(EUREF Technical Note 1, as published in EPSG and run by PROJ) at the observation epoch.

Supported source frames (IGS frames are treated as their ITRF parent, mm-level difference):
  ITRF2020 / IGS20 / IGb20   EPSG:9989 -> EPSG:7931
  ITRF2014 / IGS14 / IGb14   EPSG:7912 -> EPSG:7931
  ITRF2008 / IGS08 / IGb08   EPSG:7911 -> EPSG:7931

Examples
  python ppp_to_etrf2000.py --selftest
  python ppp_to_etrf2000.py --frame ITRF2020 --epoch 2026-11-14 --in ppp.csv --out etrf.csv
  python ppp_to_etrf2000.py --frame IGS20 --epoch-col epoch --in ppp.csv --out etrf.csv --lat Lat --lon Lon --h Hell
  python ppp_to_etrf2000.py --frame ITRF2020 --epoch 2026.87 --xyz X Y Z --in ppp.csv --out etrf.csv
  # one step to Stereo 70 + MN75 through ro_transform.py (ROMGEO grid, skill ro-coordinates-datums):
  python ppp_to_etrf2000.py --frame ITRF2020 --epoch 2026.87 --in ppp.csv --out st70.csv --st70 --grid rom_grid3d_25.09.spg

Output columns: lat_etrf2000, lon_etrf2000 (deg), h_etrf2000 (ellipsoidal, m), and the applied
shift dN_m, dE_m, dh_m (ETRF2000 minus ITRF). With --st70 also N_X, E_Y, H_MN75 from ROMGEO.
The output is ETRF2000 at the observation epoch. Residual intraplate motion inside ETRF2000
(mm/yr level) is not modelled: tie cm-critical work to ROMPOS stations instead of PPP.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import math
import os
import sys
from pathlib import Path

import numpy as np

TARGET = "EPSG:7931"  # ETRF2000 geographic 3D (pyproj/PROJ ship it; EPSG:11113 ETRS89-ROU is too new)
FRAMES = {
    "ITRF2020": "EPSG:9989", "IGS20": "EPSG:9989", "IGB20": "EPSG:9989",
    "ITRF2014": "EPSG:7912", "IGS14": "EPSG:7912", "IGB14": "EPSG:7912",
    "ITRF2008": "EPSG:7911", "IGS08": "EPSG:7911", "IGB08": "EPSG:7911",
}
GEOCENTRIC = {"EPSG:9989": "EPSG:9988", "EPSG:7912": "EPSG:7789", "EPSG:7911": "EPSG:5332"}
RO_BOX = (43.6, 48.3, 20.2, 29.8)  # rough onshore box, plausibility warning only
RO_TRANSFORM = Path(__file__).resolve().parents[2] / "ro-coordinates-datums" / "scripts" / "ro_transform.py"

# Regression fixture: ITRF2020 (lat, lon, h) at the epoch -> ETRF2000 (lat, lon, h).
# Produced with PROJ 9.8.1 / pyproj 3.8.0 on 2026-12-05; tolerance 0.1 mm.
FIXTURE = {
    "Bucuresti 2026.9": ((44.4268, 26.1025, 120.0, 2026.9), (44.426794628493, 26.102488986925, 120.000915)),
    "Cluj 2026.9": ((46.7712, 23.6236, 400.0, 2026.9), (46.771194519206, 23.623588984846, 399.995119)),
    "Constanta 2015.0": ((44.1598, 28.6348, 40.0, 2015.0), (44.159796190871, 28.634792394909, 40.007692)),
}


def decimal_year(value: str | float) -> float:
    """'2026.87' or '2026-11-14' (optionally with time) -> decimal year."""
    s = str(value).strip().replace(",", ".")
    try:
        y = float(s)
    except ValueError:
        try:
            d = dt.datetime.fromisoformat(s)
        except ValueError:
            raise ValueError(f"epoch '{value}' is neither a decimal year nor an ISO date") from None
        start = dt.datetime(d.year, 1, 1, tzinfo=d.tzinfo)
        end = dt.datetime(d.year + 1, 1, 1, tzinfo=d.tzinfo)
        y = d.year + (d - start).total_seconds() / (end - start).total_seconds()
    if not 1990.0 <= y <= 2100.0:
        raise ValueError(f"epoch {y} outside 1990-2100: check that it is a decimal year")
    return y


def transformer(frame: str, geocentric: bool = False):
    from pyproj import Transformer

    src = FRAMES[frame.upper()]
    if geocentric:
        src = GEOCENTRIC[src]
    return Transformer.from_crs(src, TARGET, always_xy=True), src


def to_etrf2000(frame, epoch, lat=None, lon=None, h=None, xyz=None):
    """Return (lat, lon, h, src_epsg, pipeline). epoch is a scalar or an array of decimal years."""
    t, src = transformer(frame, geocentric=xyz is not None)
    if xyz is not None:
        x, y, z = (np.asarray(a, float) for a in xyz)
        n = x.size
        a, b, c = x, y, z
    else:
        lat, lon, h = (np.asarray(a, float) for a in (lat, lon, h))
        n = lat.size
        a, b, c = lon, lat, h
    ep = np.broadcast_to(np.asarray(epoch, float), (n,)).copy()
    lon_e, lat_e, h_e, _ = t.transform(a, b, c, ep)
    lat_e, lon_e, h_e = (np.asarray(v, float) for v in (lat_e, lon_e, h_e))
    if not np.all(np.isfinite([lat_e, lon_e, h_e])):
        raise RuntimeError("PROJ returned non-finite values: check the input columns and epoch")
    return lat_e, lon_e, h_e, src, t.description


def source_geographic(frame, x, y, z):
    """Geocentric ITRF -> geographic ITRF, only to report the shift in metres."""
    from pyproj import Transformer

    src = FRAMES[frame.upper()]
    t = Transformer.from_crs(GEOCENTRIC[src], src, always_xy=True)
    lon, lat, h = t.transform(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
    return np.asarray(lat), np.asarray(lon), np.asarray(h)


def shift_m(lat0, lon0, h0, lat1, lon1, h1):
    """Local shift (ETRF2000 minus source) in metres, GRS80 radii of curvature."""
    a, e2 = 6378137.0, 0.00669438002290
    phi = np.radians(lat0)
    w = np.sqrt(1 - e2 * np.sin(phi) ** 2)
    m = a * (1 - e2) / w**3
    nu = a / w
    dn = np.radians(lat1 - lat0) * (m + h0)
    de = np.radians(lon1 - lon0) * (nu + h0) * np.cos(phi)
    return dn, de, h1 - h0


def load_ro_transform():
    if not RO_TRANSFORM.exists():
        sys.exit(f"--st70 needs ro_transform.py from skill ro-coordinates-datums, not found at {RO_TRANSFORM}")
    spec = importlib.util.spec_from_file_location("ro_transform", RO_TRANSFORM)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def selftest():
    names = list(FIXTURE)
    inp = np.array([FIXTURE[k][0] for k in names])
    exp = np.array([FIXTURE[k][1] for k in names])
    lat, lon, h, _, desc = to_etrf2000("ITRF2020", inp[:, 3], inp[:, 0], inp[:, 1], inp[:, 2])
    dn, de, dh = shift_m(exp[:, 0], exp[:, 1], exp[:, 2], lat, lon, h)
    worst = float(np.max(np.abs(np.concatenate([dn, de, dh]))))
    ok = worst < 1e-4
    print(f"pipeline: {desc}")
    print(f"regression vs fixture (ITRF2020 -> ETRF2000): max diff {worst * 1000:.3f} mm -> {'OK' if ok else 'FAIL'}")
    sn, se, sh = shift_m(inp[:, 0], inp[:, 1], inp[:, 2], lat, lon, h)
    for k, a, b, c in zip(names, sn, se, sh):
        print(f"  {k:18s} shift dN {a:+.3f} m, dE {b:+.3f} m, dh {c:+.3f} m, horizontal {math.hypot(a, b):.3f} m")
    return ok


def _lines(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [ln for ln in f if not ln.startswith("#")]


def sniff(lines):
    try:
        return csv.Sniffer().sniff("".join(lines[:50]), delimiters=",;\t").delimiter
    except csv.Error:
        return ","


def run_file(a):
    lines = _lines(a.inp)
    delim = sniff(lines)
    rows = list(csv.DictReader(lines, delimiter=delim))
    if not rows:
        sys.exit("empty input")

    def col(name, conv=float):
        if name not in rows[0]:
            sys.exit(f"column '{name}' not found; have {list(rows[0])}")
        return [conv(r[name].replace(",", ".") if conv is float else r[name]) for r in rows]

    try:
        epoch = np.array(col(a.epoch_col, decimal_year)) if a.epoch_col else decimal_year(a.epoch)
    except ValueError as e:
        sys.exit(str(e))

    if a.xyz:
        x, y, z = (col(c) for c in a.xyz)
        lat0, lon0, h0 = source_geographic(a.frame, x, y, z)
        lat, lon, h, src, desc = to_etrf2000(a.frame, epoch, xyz=(x, y, z))
    else:
        lat0, lon0, h0 = (np.array(col(c)) for c in (a.lat, a.lon, a.h))
        lat, lon, h, src, desc = to_etrf2000(a.frame, epoch, lat0, lon0, h0)

    outside = ~((RO_BOX[0] <= lat) & (lat <= RO_BOX[1]) & (RO_BOX[2] <= lon) & (lon <= RO_BOX[3]))
    if outside.any():
        print(f"warning: {int(outside.sum())} point(s) outside the Romania box: check lat/lon columns", file=sys.stderr)

    dn, de, dh = shift_m(lat0, lon0, h0, lat, lon, h)
    for r, *v in zip(rows, lat, lon, h, dn, de, dh):
        r.update(lat_etrf2000=f"{v[0]:.9f}", lon_etrf2000=f"{v[1]:.9f}", h_etrf2000=f"{v[2]:.4f}",
                 dN_m=f"{v[3]:.4f}", dE_m=f"{v[4]:.4f}", dh_m=f"{v[5]:.4f}")

    ep_txt = f"column {a.epoch_col}" if a.epoch_col else f"{float(epoch):.4f}"
    header = f"# source {a.frame.upper()} ({src}) epoch {ep_txt} -> ETRS89-ROU [ETRF2000] ({TARGET}) at that epoch; PROJ: {desc}"
    if a.st70:
        rt = load_ro_transform()
        t, version = rt.load(a.grid)
        n, e, H = rt.to_st70(t, lat, lon, h)
        for r, *v in zip(rows, n, e, H):
            r.update(N_X=f"{v[0]:.3f}", E_Y=f"{v[1]:.3f}", H_MN75=f"{v[2]:.3f}")
        header += f"\n# then ROMGEO grid {version} via ro_transform.py: ETRS89->Stereo70 (EPSG:3844) + MN75 (EPSG:5781); axis N_X=north E_Y=east"

    with open(a.out, "w", newline="", encoding="utf-8") as f:
        f.write(header + f"; input {os.path.basename(a.inp)}\n")
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=delim)
        w.writeheader()
        w.writerows(rows)
    hz = np.hypot(dn, de)
    print(f"{len(rows)} points -> {a.out}; horizontal shift {hz.min():.3f}-{hz.max():.3f} m, dh {dh.min():+.3f}..{dh.max():+.3f} m")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--selftest", action="store_true")
    p.add_argument("--frame", type=str.upper, choices=sorted(FRAMES), help="frame of the PPP result")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--epoch", help="observation epoch for all points: decimal year or ISO date")
    g.add_argument("--epoch-col", help="column holding the epoch per point (decimal year or ISO date)")
    p.add_argument("--in", dest="inp")
    p.add_argument("--out")
    p.add_argument("--lat", default="lat")
    p.add_argument("--lon", default="lon")
    p.add_argument("--h", default="h", help="ellipsoidal height column")
    p.add_argument("--xyz", nargs=3, metavar=("X", "Y", "Z"), help="geocentric input columns instead of lat/lon/h")
    p.add_argument("--st70", action="store_true", help="continue to Stereo 70 + MN75 with ro_transform.py (ROMGEO)")
    p.add_argument("--grid", help="ROMGEO .spg grid for --st70 (or env ROMGEO_GRID)")
    a = p.parse_args(argv)
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if not (a.frame and a.inp and a.out):
        p.error("need --selftest, or --frame/--in/--out")
    if not (a.epoch or a.epoch_col):
        p.error("the observation epoch is required (--epoch or --epoch-col): without it the result can be off by decimetres")
    run_file(a)


if __name__ == "__main__":
    main()
