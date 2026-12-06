#!/usr/bin/env python3
"""Resolve a Romanian locality to its SIRUTA code and extract the official UAT limit in EPSG:3844.

What it does
  * reads the INS SIRUTA register (CSV from data.gov.ro, any recent edition)
  * matches a locality name (diacritics, cedilla/comma and case do not matter), optionally inside one county
  * climbs from a village / component locality to its UAT (SIRSUP) and checks the SIRUTA control digit
  * reads the ANCPI "Unitate_administrativa_UAT" layer (zip or .shp), selects natCode == SIRUTA,
    reprojects to Stereo 70 (EPSG:3844) when the file is in another CRS, optionally buffers it
  * writes the polygon as GeoJSON (EPSG:3844, legacy "crs" member) and appends a data-register row
    per input dataset (source URL, retrieval date, licence, attribution, CRS, checksum)
Without local files it finds the newest editions through the data.gov.ro CKAN API and caches them.

Usage
  python uat_lookup.py siruta "Florești" --judet CJ
  python uat_lookup.py boundary "Florești" --judet CJ --buffer 500 --out floresti_3844.geojson \
         --register data-register.csv [--siruta-csv siruta.csv] [--uat-file unitate_administrativa_uat.zip]
  python uat_lookup.py boundary --code <SIRUTA> --uat-file unitate_administrativa_uat.zip

Exit codes: 0 ok, 2 no match or ambiguous match (candidates are printed), 1 other errors.
Accuracy: the limit is the ANCPI administrative layer (cartographic, not a cadastral survey). A CRS change
done here uses PROJ's Helmert parameters (metre level); survey-grade work goes through ROMGEO.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

CKAN = "https://data.gov.ro/api/3/action/package_search"
TARGET_EPSG = 3844
USER_AGENT = "romania-geodesy-skills/uat_lookup"

TIP = {
    40: "județ / municipiul București", 1: "municipiu reședință de județ", 2: "oraș",
    3: "comună", 4: "municipiu", 5: "oraș reședință de județ", 6: "sector al municipiului București",
    9: "localitate componentă, reședință de municipiu", 10: "localitate componentă a unui municipiu",
    11: "sat ce aparține de municipiu", 17: "localitate componentă, reședință de oraș",
    18: "localitate componentă a unui oraș", 19: "sat ce aparține de oraș",
    22: "sat reședință de comună", 23: "sat ce aparține de comună",
}
# INS county codes (JUD) by vehicle-plate abbreviation
PLATE = {
    "AB": 1, "AR": 2, "AG": 3, "BC": 4, "BH": 5, "BN": 6, "BT": 7, "BV": 8, "BR": 9, "BZ": 10,
    "CS": 11, "CJ": 12, "CT": 13, "CV": 14, "DB": 15, "DJ": 16, "GL": 17, "GJ": 18, "HR": 19,
    "HD": 20, "IL": 21, "IS": 22, "IF": 23, "MM": 24, "MH": 25, "MS": 26, "NT": 27, "OT": 28,
    "PH": 29, "SM": 30, "SJ": 31, "SB": 32, "SV": 33, "TR": 34, "TM": 35, "TL": 36, "VS": 37,
    "VL": 38, "VN": 39, "B": 40, "CL": 51, "GR": 52,
}
PREFIXES = ("JUDETUL ", "MUNICIPIUL ", "ORASUL ", "ORAS ", "COMUNA ", "SATUL ", "SAT ")
LICENCES = {
    "cc-by-4.0": ("CC BY 4.0", "Sursa: {publisher}, {title} (data.gov.ro), licență CC BY 4.0"),
    "uk-ogl": ("OGL-ROU-1.0", "Conține informații publice în baza Licenței pentru Guvernare Deschisă v1.0"),
    "ogl-rou-1.0": ("OGL-ROU-1.0", "Conține informații publice în baza Licenței pentru Guvernare Deschisă v1.0"),
}


class LookupError_(Exception):
    """No match or ambiguous match; carries the candidates."""

    def __init__(self, msg, candidates=()):
        super().__init__(msg)
        self.candidates = list(candidates)


# ---------------------------------------------------------------- SIRUTA
def norm(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().upper()
    s = re.sub(r"[^A-Z0-9]+", " ", s).strip()
    for p in PREFIXES:
        if s.startswith(p):
            s = s[len(p):]
            break
    return s


def control_digit_ok(code: int) -> bool:
    """INS control digit: weights 7,5,3,2,1 on the 5-digit number; digit sums of the products;
    (11 - sum % 10) % 10. A few historic codes are padded on the right instead of the left."""
    s = str(int(code))
    for padded in (s.zfill(6), s.ljust(6, "0")):
        body, ctrl = padded[:5], int(padded[5])
        tot = sum(sum(int(d) for d in str(int(a) * w)) for a, w in zip(body, (7, 5, 3, 2, 1)))
        if (11 - tot % 10) % 10 == ctrl:
            return True
    return False


def read_text(data: bytes) -> str:
    for enc in ("utf-8-sig", "cp1250"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def load_siruta(path) -> list[dict]:
    text = read_text(Path(path).read_bytes())
    first = text.splitlines()[0]
    delim = ";" if first.count(";") >= first.count(",") else ","
    rows = []
    for raw in csv.DictReader(io.StringIO(text), delimiter=delim):
        r = {k.strip().upper(): (v or "").strip() for k, v in raw.items() if k}
        try:
            rows.append({
                "siruta": int(r["SIRUTA"]), "name": r["DENLOC"], "jud": int(r["JUD"] or 0),
                "sirsup": int(r["SIRSUP"] or 0), "tip": int(r["TIP"] or 0),
                "niv": int(r.get("NIV") or 0), "codp": r.get("CODP", ""),
            })
        except (KeyError, ValueError):
            continue
    if not rows:
        raise SystemExit(f"{path}: no SIRUTA rows read (expected columns SIRUTA;DENLOC;JUD;SIRSUP;TIP;NIV)")
    return rows


def county_code(rows, judet) -> int | None:
    if judet in (None, ""):
        return None
    j = str(judet).strip()
    if j.isdigit():
        return int(j)
    if j.upper() in PLATE:
        return PLATE[j.upper()]
    key = norm(j)
    for r in rows:
        if r["tip"] == 40 and norm(r["name"]) in (key, f"MUNICIPIUL {key}".strip()):
            return r["jud"]
        if r["tip"] == 40 and norm(r["name"]).endswith(key):
            return r["jud"]
    raise LookupError_(f"county not recognised: {judet!r} (use a plate code like CJ, the INS code, or the name)")


def find(rows, name, judet=None) -> list[dict]:
    jud = county_code(rows, judet)
    key = norm(name)
    pool = [r for r in rows if r["tip"] != 40 and (jud is None or r["jud"] == jud)]
    exact = [r for r in pool if norm(r["name"]) == key]
    if exact:
        return exact
    return [r for r in pool if norm(r["name"]).startswith(key)][:30]


def uat_of(rec, by_code) -> dict:
    """The UAT (municipiu/oraș/comună/sector) that owns a SIRUTA record."""
    if rec["tip"] == 40:
        raise LookupError_(f"{rec['name']} is a county, not a UAT")
    if rec["niv"] == 2 or rec["tip"] in (1, 2, 3, 4, 5, 6):
        return rec
    parent = by_code.get(rec["sirsup"])
    if parent is None:
        raise LookupError_(f"parent {rec['sirsup']} of {rec['siruta']} missing from the register")
    return uat_of(parent, by_code)


def describe(rec, by_code) -> dict:
    county = next((r["name"] for r in by_code.values() if r["tip"] == 40 and r["jud"] == rec["jud"]), "")
    uat = uat_of(rec, by_code) if rec["tip"] != 40 else rec
    return {
        "siruta": rec["siruta"], "name": rec["name"], "type": TIP.get(rec["tip"], str(rec["tip"])),
        "level": rec["niv"], "county": county, "county_code": rec["jud"],
        "uat_siruta": uat["siruta"], "uat_name": uat["name"],
        "control_digit_ok": control_digit_ok(rec["siruta"]),
    }


def resolve(rows, name=None, judet=None, code=None) -> tuple[dict, dict]:
    by_code = {r["siruta"]: r for r in rows}
    if code is not None:
        rec = by_code.get(int(code))
        if rec is None:
            raise LookupError_(f"SIRUTA {code} not in the register")
    else:
        hits = find(rows, name, judet)
        if not hits:
            raise LookupError_(f"no locality named {name!r}" + (f" in county {judet}" if judet else ""))
        uats = {uat_of(h, by_code)["siruta"] for h in hits}
        if len(hits) > 1 and (len(uats) > 1 or norm(hits[0]["name"]) != norm(name)):
            raise LookupError_(f"{len(hits)} matches for {name!r}; add --judet or use --code",
                               [describe(h, by_code) for h in hits])
        # a UAT and its own seat village share the name: prefer the UAT record
        rec = next((h for h in hits if h["niv"] == 2), hits[0])
    return rec, uat_of(rec, by_code)


# ---------------------------------------------------------------- UAT layer
def load_uat_layer(path, src_crs=None):
    """Return (records, crs) from a shapefile or a zip holding one. records: list of (attrs, geometry)."""
    import shapefile  # pyshp
    from shapely.geometry import shape
    from pyproj import CRS

    p = Path(path)
    if zipfile.is_zipfile(p):
        z = zipfile.ZipFile(p)
        shp = [n for n in z.namelist() if n.lower().endswith(".shp")]
        if not shp:
            raise SystemExit(f"{p}: zip without a .shp")
        pick = next((n for n in shp if "unitate" in n.lower() and "uat" in n.lower()), shp[0])
        stem = pick[:-4]
        get = lambda ext: next((z.read(n) for n in z.namelist() if n.lower() == (stem + ext).lower()), None)
        shp_b, dbf_b, shx_b, prj_b = get(".shp"), get(".dbf"), get(".shx"), get(".prj")
        cpg = get(".cpg")
    else:
        stem = str(p)[:-4] if p.suffix.lower() == ".shp" else str(p)
        rd = lambda ext: Path(stem + ext).read_bytes() if Path(stem + ext).exists() else None
        shp_b, dbf_b, shx_b, prj_b, cpg = rd(".shp"), rd(".dbf"), rd(".shx"), rd(".prj"), rd(".cpg")
    if shp_b is None or dbf_b is None:
        raise SystemExit(f"{path}: .shp/.dbf not found")
    enc = (cpg.decode("ascii", "ignore").strip() if cpg else "") or "utf-8"
    if src_crs:
        crs = CRS.from_user_input(src_crs)
    elif prj_b:
        crs = CRS.from_wkt(prj_b.decode("latin-1"))
    else:
        raise SystemExit(f"{path}: no .prj; pass --src-crs (ANCPI products are usually EPSG:3844)")
    r = shapefile.Reader(shp=io.BytesIO(shp_b), dbf=io.BytesIO(dbf_b),
                         shx=io.BytesIO(shx_b) if shx_b else None, encoding=enc, encodingErrors="replace")
    fields = [f[0] for f in r.fields[1:]]
    out = [(dict(zip(fields, sr.record)), shape(sr.shape.__geo_interface__)) for sr in r.iterShapeRecords()]
    return out, crs


def field(attrs, name):
    for k, v in attrs.items():
        if k.lower() == name.lower():
            return v
    return None


def is_stereo70_by_parameters(crs) -> bool:
    """True when a .prj carries the Stereo 70 projection on the Krasovsky ellipsoid, whatever its datum label.

    ANCPI's Unitate_administrativa_UAT.prj (edition 07.03.2024) is named "Romania_double_stereo" and labels
    the datum GCS_Pulkovo_1942, not Pulkovo 1942(58). The coordinates are Stereo 70 all the same. Taken
    at face value, PROJ applies the Pulkovo 1942 -> 1942(58) datum shift and moves the polygon by about
    4.7 m (measured at Lehliu-Gară: dE -3.80 m, dN -2.77 m). Same projection + same ellipsoid = Stereo 70.
    """
    if not crs.is_projected:
        return False
    ell = crs.ellipsoid
    if ell is None or abs(ell.semi_major_metre - 6378245.0) > 0.01 or abs(ell.inverse_flattening - 298.3) > 1e-6:
        return False
    conv = crs.coordinate_operation
    if conv is None or "stereographic" not in conv.method_name.lower() or "polar" in conv.method_name.lower():
        return False
    want = {"latitude of natural origin": 46.0, "longitude of natural origin": 25.0,
            "scale factor at natural origin": 0.99975, "false easting": 500000.0, "false northing": 500000.0}
    got = {p.name.lower(): p.value for p in conv.params}
    return all(k in got and abs(got[k] - v) < 1e-9 * max(1.0, abs(v)) for k, v in want.items())


def uat_polygon(records, crs, siruta: int):
    import numpy as np
    import shapely
    from pyproj import CRS, Transformer
    from shapely.ops import unary_union

    geoms = [g for a, g in records if str(field(a, "natCode") or "").strip().lstrip("0") == str(siruta)]
    if not geoms:
        raise LookupError_(f"natCode {siruta} not in the UAT layer (check that both files are from the same period)")
    attrs = next(a for a, g in records if str(field(a, "natCode") or "").strip().lstrip("0") == str(siruta))
    geom = unary_union(geoms)
    target = CRS.from_epsg(TARGET_EPSG)
    # ESRI-style .prj files rarely compare equal to the EPSG definition; identify them instead
    transformed = not (crs.to_epsg(min_confidence=70) == TARGET_EPSG or crs.equals(target, ignore_axis_order=True)
                       or is_stereo70_by_parameters(crs))
    if transformed:
        tr = Transformer.from_crs(crs, target, always_xy=True)
        geom = shapely.transform(geom, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))
    if not geom.is_valid:
        geom = geom.buffer(0)
    return geom, attrs, transformed


def crs_label(crs) -> str:
    epsg = crs.to_epsg(min_confidence=70)
    return f"EPSG:{epsg}" if epsg else crs.name


def write_geojson(path, geom, props):
    from shapely.geometry import mapping
    fc = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": f"urn:ogc:def:crs:EPSG::{TARGET_EPSG}"}},
        "features": [{"type": "Feature", "properties": props, "geometry": mapping(geom)}],
    }
    Path(path).write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- data.gov.ro discovery + register
def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pick_resource(packages, kind):
    """Newest matching resource from CKAN package_search results. kind: 'siruta' or 'uat'."""
    best = None
    for p in packages:
        org = (p.get("organization") or {}).get("name", "")
        for r in p.get("resources", []):
            label = f"{r.get('name', '')} {r.get('url', '')}".lower()
            fmt = (r.get("format") or "").lower()
            if kind == "siruta":
                ok = org == "institutul-national-de-statistica" and fmt == "csv" and "siruta" in label \
                    and not any(x in label for x in ("jud", "zone"))
            else:
                ok = org == "ancpi" and "unitate_administrativa_uat" in label and fmt in ("shp", "zip", "zip, shp")
            if not ok:
                continue
            stamp = r.get("last_modified") or r.get("created") or p.get("metadata_modified") or ""
            if best is None or stamp > best[0]:
                best = (stamp, p, r)
    if best is None:
        raise SystemExit(f"no {kind} resource found on data.gov.ro")
    return best[1], best[2]


def http_get(url, timeout=60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch(kind, cache: Path) -> tuple[Path, dict]:
    q = {"siruta": "siruta", "uat": "unitati administrativ teritoriale"}[kind]
    url = CKAN + "?" + urllib.parse.urlencode({"q": q, "rows": 50})
    pkgs = json.loads(http_get(url))["result"]["results"]
    pkg, res = pick_resource(pkgs, kind)
    cache.mkdir(parents=True, exist_ok=True)
    dest = cache / Path(urllib.parse.urlparse(res["url"]).path).name
    if not dest.exists():
        dest.write_bytes(http_get(res["url"], timeout=300))
    return dest, source_meta(pkg, res)


def source_meta(pkg, res) -> dict:
    lic_id = (pkg.get("license_id") or "").lower()
    short, attribution = LICENCES.get(lic_id, (pkg.get("license_title") or lic_id or "unknown", "check the licence"))
    publisher = (pkg.get("organization") or {}).get("title") or (pkg.get("organization") or {}).get("name", "")
    return {
        "dataset": pkg.get("title") or pkg.get("name"), "source_url": res.get("url", ""),
        "publisher": publisher, "edition": res.get("last_modified") or res.get("created") or "",
        "licence": short,
        "attribution": attribution.format(publisher=publisher, title=pkg.get("title") or pkg.get("name")),
    }


REGISTER_COLS = ["dataset", "file", "source_url", "publisher", "edition", "retrieved_utc", "licence",
                 "attribution", "crs", "vertical_datum", "accuracy", "sha256", "notes"]


def register(path, rows):
    p = Path(path)
    seen = set()
    if p.exists():
        with p.open(encoding="utf-8", newline="") as f:
            seen = {(r["dataset"], r["sha256"]) for r in csv.DictReader(f)}
    new = [r for r in rows if (r["dataset"], r["sha256"]) not in seen]
    write_header = not p.exists()
    with p.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=REGISTER_COLS)
        if write_header:
            w.writeheader()
        for r in new:
            w.writerow({k: r.get(k, "") for k in REGISTER_COLS})
    return len(new)


def local_meta(kind, path) -> dict:
    if kind == "siruta":
        return {"dataset": "SIRUTA (INS), local copy", "publisher": "Institutul Național de Statistică",
                "licence": "check the data.gov.ro page of the edition used (recent editions: CC BY 4.0)",
                "attribution": "Sursa: INS, SIRUTA (data.gov.ro)"}
    return {"dataset": "Unități administrativ-teritoriale (ANCPI), local copy",
            "publisher": "Agenția Națională de Cadastru și Publicitate Imobiliară",
            "licence": "check the data.gov.ro page of the edition used (2020+ editions: CC BY 4.0)",
            "attribution": "Sursa: ANCPI, Unități administrativ-teritoriale (data.gov.ro)"}


# ---------------------------------------------------------------- CLI
def get_inputs(args, need_uat):
    cache = Path(args.cache)
    if args.siruta_csv:
        s_path, s_meta = Path(args.siruta_csv), local_meta("siruta", args.siruta_csv)
    elif args.offline:
        raise SystemExit("--offline needs --siruta-csv")
    else:
        s_path, s_meta = fetch("siruta", cache)
    u_path = u_meta = None
    if need_uat:
        if args.uat_file:
            u_path, u_meta = Path(args.uat_file), local_meta("uat", args.uat_file)
        elif args.offline:
            raise SystemExit("--offline needs --uat-file")
        else:
            u_path, u_meta = fetch("uat", cache)
    return s_path, s_meta, u_path, u_meta


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("siruta", "boundary"):
        sp = sub.add_parser(name)
        sp.add_argument("name", nargs="?", help="locality or UAT name")
        sp.add_argument("--code", type=int, help="SIRUTA code instead of a name")
        sp.add_argument("--judet", help="county: plate code (CJ), INS code (12) or name")
        sp.add_argument("--siruta-csv", help="local SIRUTA CSV (default: newest INS edition on data.gov.ro)")
        sp.add_argument("--cache", default=os.environ.get("RO_GEODATA_CACHE", ".ro-geodata-cache"))
        sp.add_argument("--offline", action="store_true", help="never download")
        sp.add_argument("--register", help="data-register CSV to append to")
    b = sub.choices["boundary"]
    b.add_argument("--uat-file", help="ANCPI Unitate_administrativa_UAT .zip or .shp")
    b.add_argument("--src-crs", help="CRS of the UAT layer when it has no .prj, e.g. EPSG:3844")
    b.add_argument("--buffer", type=float, default=0.0, help="buffer in metres (EPSG:3844)")
    b.add_argument("--out", help="output GeoJSON in EPSG:3844")
    args = ap.parse_args(argv)
    if not args.name and args.code is None:
        ap.error("give a name or --code")

    try:
        s_path, s_meta, u_path, u_meta = get_inputs(args, args.cmd == "boundary")
        rows = load_siruta(s_path)
        rec, uat = resolve(rows, args.name, args.judet, args.code)
        by_code = {r["siruta"]: r for r in rows}
        report = describe(rec, by_code)
        report["match"] = "code" if args.code is not None else (
            "exact" if norm(rec["name"]) == norm(args.name) else "prefix (check it is the place you meant)")
        today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        reg_rows = [{**s_meta, "file": str(s_path), "retrieved_utc": today, "crs": "n/a (table)",
                     "vertical_datum": "n/a", "accuracy": "n/a", "sha256": sha256(s_path)}]
        if args.cmd == "boundary":
            records, crs = load_uat_layer(u_path, args.src_crs)
            geom, attrs, transformed = uat_polygon(records, crs, uat["siruta"])
            area = geom.area
            if args.buffer:
                geom = geom.buffer(args.buffer)
            report.update({
                "uat_layer_name": field(attrs, "name"), "uat_layer_level": field(attrs, "natLevName"),
                "source_crs": crs_label(crs), "output_crs": f"EPSG:{TARGET_EPSG}",
                "reprojected": transformed, "area_ha": round(area / 1e4, 2), "buffer_m": args.buffer,
                "bbox_3844": [round(v, 2) for v in geom.bounds],
            })
            if args.out:
                write_geojson(args.out, geom, {
                    "natCode": uat["siruta"], "name": uat["name"], "buffer_m": args.buffer,
                    "source": u_meta["dataset"], "licence": u_meta["licence"]})
                report["out"] = args.out
                report["clip_hint"] = (f"gdalwarp -cutline {args.out} -crop_to_cutline -t_srs EPSG:3844 in.tif out.tif"
                                       f"  |  ogr2ogr -clipsrc {args.out} -t_srs EPSG:3844 out.gpkg in.gpkg")
            note = "reprojected with PROJ (metre level)" if transformed else "native EPSG:3844 (Stereo 70 by projection parameters), no transformation"
            reg_rows.append({**u_meta, "file": str(u_path), "retrieved_utc": today,
                             "crs": f"{crs_label(crs)} -> EPSG:{TARGET_EPSG}" if transformed else f"EPSG:{TARGET_EPSG}",
                             "vertical_datum": "n/a (2D)", "accuracy": "cartographic; not a cadastral survey",
                             "sha256": sha256(u_path), "notes": note})
        if args.register:
            report["register_rows_added"] = register(args.register, reg_rows)
        report["sources"] = [{k: r[k] for k in ("dataset", "licence", "attribution", "sha256")} for r in reg_rows]
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except LookupError_ as e:
        print(json.dumps({"error": str(e), "candidates": e.candidates}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
