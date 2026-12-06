"""uat_lookup.py: SIRUTA resolution, UAT polygon extraction in EPSG:3844, data register.

All inputs are synthetic and built here (fictional localities, valid SIRUTA control digits),
so the tests run offline. Real files from data.gov.ro use the same columns.
"""
import csv
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/ro-geodata-sources/scripts/uat_lookup.py"
spec = importlib.util.spec_from_file_location("uat_lookup", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def code(n: int) -> int:
    """Append the INS control digit to a 5-digit number."""
    body = str(n).zfill(5)
    tot = sum(sum(int(d) for d in str(int(a) * w)) for a, w in zip(body, (7, 5, 3, 2, 1)))
    return int(body + str((11 - tot % 10) % 10))


CJ, AB = code(1200), code(100)
TESTENI_CJ, TESTENI_CJ_SAT, STIUBEI = code(90001), code(90002), code(90003)
TESTENI_AB, VALEA = code(90011), code(90012)
MUN, MUN_LC = code(90021), code(90022)
# SIRUTA, DENLOC, JUD, SIRSUP, TIP, NIV  (cedilla diacritics, as in older INS files)
ROWS = [
    (CJ, "JUDEŢUL CLUJ", 12, 1, 40, 1),
    (TESTENI_CJ, "TESTENI", 12, CJ, 3, 2),
    (TESTENI_CJ_SAT, "TESTENI", 12, TESTENI_CJ, 22, 3),
    (STIUBEI, "ŞTIUBEI", 12, TESTENI_CJ, 23, 3),
    (MUN, "MUNICIPIUL ORAŞTEST", 12, CJ, 4, 2),
    (MUN_LC, "ORAŞTEST", 12, MUN, 9, 3),
    (AB, "JUDEŢUL ALBA", 1, 1, 40, 1),
    (TESTENI_AB, "TESTENI", 1, AB, 3, 2),
    (VALEA, "VALEA TESTENI", 1, TESTENI_AB, 23, 3),
]


@pytest.fixture
def siruta_csv(tmp_path):
    p = tmp_path / "siruta_synthetic.csv"
    lines = ['"SIRUTA";"DENLOC";"CODP";"JUD";"SIRSUP";"TIP";"NIV";"MED";"REGIUNE";"FSJ";"FSL";"NUTS"']
    for s, n, j, sup, t, niv in ROWS:
        lines.append(f'"{s}";"{n}";"0";"{j}";"{sup}";"{t}";"{niv}";"3";"6";"1";"1";"RO113"')
    p.write_bytes("\r\n".join(lines).encode("cp1250"))  # legacy encoding + CRLF
    return p


def square(cx, cy, half):
    return [[(cx - half, cy - half), (cx - half, cy + half), (cx + half, cy + half),
             (cx + half, cy - half), (cx - half, cy - half)]]


def write_uat_layer(folder: Path, epsg: int):
    shapefile = pytest.importorskip("shapefile")
    pyproj = pytest.importorskip("pyproj")
    folder.mkdir(parents=True, exist_ok=True)
    stem = folder / "Unitate_administrativa_UAT"
    polys = {TESTENI_CJ: square(500000, 500000, 1000), TESTENI_AB: square(420000, 480000, 1500),
             MUN: square(505000, 500000, 2000)}
    tr = pyproj.Transformer.from_crs(3844, epsg, always_xy=True)
    w = shapefile.Writer(str(stem), shapeType=shapefile.POLYGON, encoding="utf-8")
    w.field("natCode", "C", 10)
    w.field("name", "C", 40)
    w.field("natLevName", "C", 20)
    for nat, rings in polys.items():
        w.poly([[tr.transform(x, y) for x, y in r] for r in rings])
        w.record(str(nat), "TESTENI" if nat != MUN else "ORAŞTEST", "comuna")
    w.close()
    Path(str(stem) + ".prj").write_text(pyproj.CRS.from_epsg(epsg).to_wkt("WKT1_ESRI"))
    Path(str(stem) + ".cpg").write_text("UTF-8")
    return Path(str(stem) + ".shp")


def run(argv, capsys):
    rc = m.main(argv)
    return rc, json.loads(capsys.readouterr().out)


# ---------- SIRUTA ----------
def test_control_digit_real_codes():
    # Municipiul București, Sector 1, Alba Iulia, Cluj-Napoca (INS methodology example + register)
    for c in (179132, 179141, 1017, 54975):
        assert m.control_digit_ok(c)
    assert not m.control_digit_ok(54976)


def test_village_climbs_to_its_uat(siruta_csv, capsys):
    rc, rep = run(["siruta", "Știubei", "--judet", "CJ", "--siruta-csv", str(siruta_csv), "--offline"], capsys)
    assert rc == 0
    assert rep["siruta"] == STIUBEI and rep["uat_siruta"] == TESTENI_CJ
    assert rep["type"] == "sat ce aparține de comună" and rep["control_digit_ok"]
    assert rep["county"] == "JUDEŢUL CLUJ" and rep["match"] == "exact"


def test_same_name_in_two_counties_is_ambiguous(siruta_csv, capsys):
    rc, rep = run(["siruta", "testeni", "--siruta-csv", str(siruta_csv), "--offline"], capsys)
    assert rc == 2
    assert {c["uat_siruta"] for c in rep["candidates"]} == {TESTENI_CJ, TESTENI_AB}


def test_county_by_name_and_uat_preferred_over_seat_village(siruta_csv, capsys):
    rc, rep = run(["siruta", "Testeni", "--judet", "Cluj", "--siruta-csv", str(siruta_csv), "--offline"], capsys)
    assert rc == 0 and rep["siruta"] == TESTENI_CJ and rep["level"] == 2


def test_municipiu_prefix_and_component_locality(siruta_csv, capsys):
    rc, rep = run(["siruta", "Oraștest", "--judet", "12", "--siruta-csv", str(siruta_csv), "--offline"], capsys)
    assert rc == 0 and rep["uat_siruta"] == MUN


# ---------- UAT boundary ----------
@pytest.mark.parametrize("epsg", [3844, 4258])
def test_boundary_in_3844_with_register(tmp_path, siruta_csv, capsys, epsg):
    pytest.importorskip("shapely")
    shp = write_uat_layer(tmp_path / f"uat_{epsg}", epsg)
    out, reg = tmp_path / "uat.geojson", tmp_path / "data-register.csv"
    argv = ["boundary", "Ştiubei", "--judet", "CJ", "--siruta-csv", str(siruta_csv), "--uat-file", str(shp),
            "--out", str(out), "--register", str(reg), "--offline"]
    rc, rep = run(argv, capsys)
    assert rc == 0, rep
    assert rep["uat_siruta"] == TESTENI_CJ and rep["output_crs"] == "EPSG:3844"
    assert rep["reprojected"] == (epsg != 3844)
    assert abs(rep["area_ha"] - 400.0) < 0.5          # 2 km x 2 km square survives the round trip
    x0, y0, x1, y1 = rep["bbox_3844"]
    assert abs(x0 - 499000) < 1 and abs(y1 - 501000) < 1
    fc = json.loads(out.read_text(encoding="utf-8"))
    assert fc["crs"]["properties"]["name"].endswith("3844")
    assert fc["features"][0]["properties"]["natCode"] == TESTENI_CJ
    rows = list(csv.DictReader(reg.open(encoding="utf-8")))
    assert len(rows) == 2 and all(len(r["sha256"]) == 64 for r in rows)
    assert rows[1]["crs"].endswith("EPSG:3844") and rows[1]["vertical_datum"] == "n/a (2D)"
    # same inputs again: no duplicate register rows
    rc, rep = run(argv, capsys)
    assert rep["register_rows_added"] == 0


def test_boundary_from_zip_with_buffer(tmp_path, siruta_csv, capsys):
    import zipfile
    shp = write_uat_layer(tmp_path / "uat", 3844)
    z = tmp_path / "unitate_administrativa_uat.zip"
    with zipfile.ZipFile(z, "w") as zf:
        for f in shp.parent.iterdir():
            zf.write(f, f"Unitate_administrativa_UAT/{f.name}")
    rc, rep = run(["boundary", "--code", str(MUN_LC), "--siruta-csv", str(siruta_csv), "--uat-file", str(z),
                   "--buffer", "100", "--offline"], capsys)
    assert rc == 0 and rep["uat_siruta"] == MUN and rep["match"] == "code"
    assert abs(rep["bbox_3844"][0] - (503000 - 100)) < 1


def test_layer_without_prj_needs_src_crs(tmp_path, siruta_csv, capsys):
    shp = write_uat_layer(tmp_path / "uat", 3844)
    shp.with_suffix(".prj").unlink()
    base = ["boundary", "--code", str(VALEA), "--siruta-csv", str(siruta_csv), "--uat-file", str(shp), "--offline"]
    with pytest.raises(SystemExit, match="no .prj"):
        m.main(base)
    rc, rep = run(base + ["--src-crs", "EPSG:3844"], capsys)
    assert rc == 0 and rep["uat_siruta"] == TESTENI_AB and not rep["reprojected"]


def test_unknown_natcode(tmp_path, capsys):
    shp = write_uat_layer(tmp_path / "uat", 3844)
    records, crs = m.load_uat_layer(shp)
    with pytest.raises(m.LookupError_):
        m.uat_polygon(records, crs, 999999)


# ---------- data.gov.ro discovery (offline: CKAN response shape) ----------
def test_pick_newest_resources():
    pkgs = [
        {"name": "siruta-2025", "license_id": "CC-BY-4.0", "organization": {"name": "institutul-national-de-statistica"},
         "resources": [{"format": "CSV", "name": "SIRUTA_S1_2025.csv", "url": "https://x/siruta_s1_2025.csv",
                        "last_modified": "2025-07-01T11:00:11"}]},
        {"name": "siruta_s1-2026", "license_id": "CC-BY-4.0", "organization": {"name": "institutul-national-de-statistica"},
         "resources": [{"format": "CSV", "name": "siruta_s1_2026.csv", "url": "https://x/siruta_s1_2026.csv",
                        "last_modified": "2026-08-11T11:42:48"},
                       {"format": "XML", "name": "Legenda SIRUTA.xml", "url": "https://x/legenda.xml",
                        "last_modified": "2026-09-01"}]},
        {"name": "siruta", "license_id": "uk-ogl", "organization": {"name": "institutul-national-de-statistica"},
         "resources": [{"format": "CSV", "name": "siruta-judete.csv", "url": "https://x/siruta-judete.csv",
                        "last_modified": "2027-01-01"}]},
        {"name": "uat-2024", "title": "Unități administrativ teritoriale 07.03.2024", "license_id": "CC-BY-4.0",
         "organization": {"name": "ancpi", "title": "ANCPI"},
         "resources": [{"format": "SHP", "name": "Unitate_administrativa_UAT.zip",
                        "url": "https://x/unitate_administrativa_uat.zip", "last_modified": "2024-05-17"},
                       {"format": "SHP", "name": "Limita_administrativa_UAT.zip",
                        "url": "https://x/limita_administrativa_uat.zip", "last_modified": "2024-05-18"}]},
        {"name": "uat-2023", "license_id": "CC-BY-4.0", "organization": {"name": "ancpi"},
         "resources": [{"format": "KMZ", "name": "UNITATE_ADMINISTRATIVA_UAT_20230131",
                        "url": "https://x/unitate_administrativa_uat.kmz", "last_modified": "2023-01-31"}]},
    ]
    pkg, res = m.pick_resource(pkgs, "siruta")
    assert res["url"].endswith("siruta_s1_2026.csv")
    meta = m.source_meta(pkg, res)
    assert meta["licence"] == "CC BY 4.0"
    pkg, res = m.pick_resource(pkgs, "uat")
    assert res["url"].endswith("unitate_administrativa_uat.zip")
    assert "ANCPI" in m.source_meta(pkg, res)["attribution"]


# ANCPI's own .prj (Unitate_administrativa_UAT, edition 07.03.2024): Stereo 70 parameters, datum label Pulkovo 1942
ANCPI_PRJ = ('PROJCS["Romania_double_stereo",GEOGCS["GCS_Pulkovo_1942",DATUM["D_Pulkovo_1942",'
             'SPHEROID["Krasovsky_1940",6378245.0,298.3]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],'
             'PROJECTION["Double_Stereographic"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",500000.0],'
             'PARAMETER["Central_Meridian",25.0],PARAMETER["Scale_Factor",0.99975],PARAMETER["Latitude_Of_Origin",46.0],'
             'UNIT["Meter",1.0]]')


def test_ancpi_prj_is_stereo70_and_not_shifted(tmp_path, siruta_csv, capsys):
    """Found on the Lehliu-Gară case study: PROJ read the ANCPI label literally and moved the UAT by ~4.7 m."""
    pytest.importorskip("shapely")
    shp = write_uat_layer(tmp_path / "uat", 3844)
    Path(str(shp)[:-4] + ".prj").write_text(ANCPI_PRJ)
    rc, rep = run(["boundary", "Ştiubei", "--judet", "CJ", "--siruta-csv", str(siruta_csv), "--uat-file", str(shp),
                   "--offline"], capsys)
    assert rc == 0 and rep["reprojected"] is False
    x0, y0, x1, y1 = rep["bbox_3844"]
    assert abs(x0 - 499000) < 0.01 and abs(y1 - 501000) < 0.01   # coordinates untouched


def test_stereo70_by_parameters_rejects_other_projections():
    from pyproj import CRS
    assert m.is_stereo70_by_parameters(CRS.from_wkt(ANCPI_PRJ))
    assert m.is_stereo70_by_parameters(CRS.from_epsg(3844))
    for other in (4258, 3035, 32635, 3395):       # geographic, LAEA, UTM 35N, Mercator
        assert not m.is_stereo70_by_parameters(CRS.from_epsg(other))
