"""Repository tests: skill format, transformation regression, privacy-safe CGXML inspection.

Transformation tests need `romgeo` and the ROMGEO grid. Get the grid with
`python scripts/fetch_grid.py` (tests/conftest.py finds it) or set ROMGEO_GRID; they skip otherwise.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------- skill format ----------
@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.name)
def test_frontmatter(skill):
    yaml = pytest.importorskip("yaml")
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    fm = yaml.safe_load(text.split("---")[1])
    assert fm["name"] == skill.name
    assert 0 < len(fm["description"]) <= 1024
    assert "<" not in fm["description"] and ">" not in fm["description"]
    assert len(text.splitlines()) < 250, "keep SKILL.md short; move detail to references/"
    for link in re.findall(r"\]\(([^)#]+)\)", text):
        if not link.startswith("http"):
            assert (skill / link).exists(), f"broken link {link}"


def test_no_personal_or_grid_files():
    banned = [p for p in ROOT.rglob("*") if p.suffix.lower() in {".spg", ".cpxml", ".cp"}]
    banned += [p for p in ROOT.rglob("*.cgxml") if not p.name.startswith("synthetic_")]
    assert not banned, banned


# ---------- ROMGEO transformation ----------
GRID = os.environ.get("ROMGEO_GRID")
needs_grid = pytest.mark.skipif(
    not (GRID and Path(GRID).exists() and importlib.util.find_spec("romgeo")),
    reason="romgeo or the ROMGEO grid missing: pip install romgeo; python scripts/fetch_grid.py",
)


@needs_grid
def test_romgeo_selftest():
    script = ROOT / "skills/ro-coordinates-datums/scripts/ro_transform.py"
    r = subprocess.run([sys.executable, str(script), "--grid", GRID, "--selftest"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "roundtrip" in r.stdout and "FAIL" not in r.stdout


@needs_grid
def test_csv_roundtrip(tmp_path):
    script = ROOT / "skills/ro-coordinates-datums/scripts/ro_transform.py"
    src = tmp_path / "in.csv"
    src.write_text("id;lat;lon;h\n1;45,6427;25,5887;650\n", encoding="utf-8")
    fwd, back = tmp_path / "st70.csv", tmp_path / "back.csv"
    subprocess.run([sys.executable, str(script), "--grid", GRID, "--to", "st70", "--in", str(src), "--out", str(fwd)], check=True)
    subprocess.run([sys.executable, str(script), "--grid", GRID, "--to", "etrs", "--in", str(fwd), "--out", str(back)], check=True)
    row = [ln for ln in back.read_text().splitlines() if not ln.startswith("#")][1].split(";")
    header = [ln for ln in back.read_text().splitlines() if not ln.startswith("#")][0].split(";")
    rec = dict(zip(header, row))
    assert abs(float(rec["N_X"]) - 460497.072) < 0.002
    assert abs(float(rec["E_Y"]) - 546004.323) < 0.002
    assert abs(float(rec["h_ell"]) - 650.0) < 0.001


# ---------- CGXML inspector ----------
def test_cgxml_inspector_synthetic(capsys):
    mod = load(ROOT / "skills/ro-cadastre-ancpi/scripts/cgxml_inspect.py")
    fixture = ROOT / "skills/ro-cadastre-ancpi/tests/fixtures/synthetic_v3.cgxml"
    with pytest.raises(SystemExit) as e:
        mod.main([str(fixture)])
    assert e.value.code == 0
    out = capsys.readouterr().out
    rep = json.loads(out)
    imm = rep["immovables"][0]
    assert imm["area_computed_m2"] == 1500.0 and imm["measured_area"] == 1500.0
    assert rep["persons"] == 1
    for secret in ("Testescu", "Ion", "0000000000000"):
        assert secret not in out, "personal data leaked"


def test_cgxml_inspector_flags_area_mismatch(tmp_path, capsys):
    mod = load(ROOT / "skills/ro-cadastre-ancpi/scripts/cgxml_inspect.py")
    src = (ROOT / "skills/ro-cadastre-ancpi/tests/fixtures/synthetic_v3.cgxml").read_text(encoding="utf-8")
    bad = tmp_path / "synthetic_bad.cgxml"
    bad.write_text(src.replace("<MEASUREDAREA>1500</MEASUREDAREA>", "<MEASUREDAREA>1520</MEASUREDAREA>"), encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        mod.main([str(bad)])
    assert e.value.code == 1
    assert "MEASUREDAREA 1520" in capsys.readouterr().out


# ---------- PPP ITRF -> ETRF2000 ----------
PPP = ROOT / "skills/ro-gnss-rompos/scripts/ppp_to_etrf2000.py"
np = pytest.importorskip("numpy")
needs_pyproj = pytest.mark.skipif(not importlib.util.find_spec("pyproj"), reason="pyproj not available")

# EUREF Technical Note 1, ITRF2020 -> ETRF2000 (EPSG:10570 family), reference epoch 2015.0.
# T in mm, D in ppb, R in mas; rates per year. Position-vector convention.
TN1_ITRF2020_ETRF2000 = dict(
    T=(53.8, 51.8, -82.2), D=2.25, R=(2.106, 12.740, -20.592),
    dT=(0.1, 0.0, -1.7), dD=0.11, dR=(0.081, 0.490, -0.792), t0=2015.0,
)


def _geodetic_to_xyz(lat, lon, h, a=6378137.0, e2=0.00669438002290):
    p, l = np.radians(lat), np.radians(lon)
    n = a / np.sqrt(1 - e2 * np.sin(p) ** 2)
    return np.array([(n + h) * np.cos(p) * np.cos(l), (n + h) * np.cos(p) * np.sin(l), (n * (1 - e2) + h) * np.sin(p)])


def _helmert14(xyz, epoch, prm):
    """Independent implementation of the 14-parameter Helmert (no PROJ)."""
    dt_ = epoch - prm["t0"]
    t = (np.array(prm["T"]) + np.array(prm["dT"]) * dt_) * 1e-3
    d = (prm["D"] + prm["dD"] * dt_) * 1e-9
    r1, r2, r3 = (np.array(prm["R"]) + np.array(prm["dR"]) * dt_) * np.radians(1 / 3_600_000)
    rot = np.array([[0, -r3, r2], [r3, 0, -r1], [-r2, r1, 0]])
    return xyz + t + d * xyz + rot @ xyz



@needs_pyproj
def test_ppp_selftest():
    r = subprocess.run([sys.executable, str(PPP), "--selftest"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "OK" in r.stdout and "FAIL" not in r.stdout


@needs_pyproj
@pytest.mark.parametrize("epoch", [2008.0, 2015.0, 2026.9, 2030.5])
def test_ppp_matches_independent_helmert(epoch):
    from pyproj import Transformer

    mod = load(PPP)
    lat, lon, h = 44.4268, 26.1025, 120.0
    la, lo, hh, _, _ = mod.to_etrf2000("ITRF2020", epoch, [lat], [lon], [h])
    got = _geodetic_to_xyz(la[0], lo[0], hh[0])
    exp = _helmert14(_geodetic_to_xyz(lat, lon, h), epoch, TN1_ITRF2020_ETRF2000)
    assert np.max(np.abs(got - exp)) < 1e-4, got - exp   # 0.1 mm
    # sanity: geocentric helper agrees with PROJ
    x, y, z = Transformer.from_crs("EPSG:9989", "EPSG:9988", always_xy=True).transform(lon, lat, h)
    assert np.max(np.abs(np.array([x, y, z]) - _geodetic_to_xyz(lat, lon, h))) < 1e-4


@needs_pyproj
def test_ppp_shift_size_and_growth():
    mod = load(PPP)
    sizes = []
    for ep in (2015.0, 2026.9):
        la, lo, hh, _, _ = mod.to_etrf2000("ITRF2020", ep, [44.4268], [26.1025], [120.0])
        dn, de, _ = mod.shift_m(np.array([44.4268]), np.array([26.1025]), np.array([120.0]), la, lo, hh)
        sizes.append(float(np.hypot(dn, de)[0]))
    assert 1.0 < sizes[1] < 1.12          # ~1.06 m in Bucuresti at 2026.9 (documented in SKILL.md)
    assert 0.022 < (sizes[1] - sizes[0]) / 11.9 < 0.030   # grows ~2.5 cm/yr


@needs_pyproj
@pytest.mark.parametrize("frame", ["ITRF2014", "IGb14", "ITRF2008"])
def test_ppp_older_frames(frame):
    mod = load(PPP)
    la, lo, hh, src, _ = mod.to_etrf2000(frame, 2026.9, [44.4268], [26.1025], [120.0])
    ref = mod.FIXTURE["Bucuresti 2026.9"][1]
    dn, de, dh = mod.shift_m(np.array([ref[0]]), np.array([ref[1]]), np.array([ref[2]]), la, lo, hh)
    assert src in ("EPSG:7912", "EPSG:7911")
    assert float(np.hypot(dn, de)[0]) < 0.03 and abs(float(dh[0])) < 0.03   # frames agree to cm level


@needs_pyproj
def test_ppp_csv_geographic_xyz_and_epoch_forms(tmp_path):
    from pyproj import Transformer

    lat, lon, h = 45.6427, 25.5887, 650.0
    x, y, z = Transformer.from_crs("EPSG:9989", "EPSG:9988", always_xy=True).transform(lon, lat, h)
    src = tmp_path / "ppp.csv"
    src.write_text(f"id;Lat;Lon;Hell;X;Y;Z;ep\n1;{lat:.9f};{lon:.9f};{h};{x:.4f};{y:.4f};{z:.4f};2026-11-14\n".replace(".", ","),
                   encoding="utf-8")
    outs = {}
    for name, extra in {
        "geo_date": ["--epoch", "2026-11-14", "--lat", "Lat", "--lon", "Lon", "--h", "Hell"],
        "geo_col": ["--epoch-col", "ep", "--lat", "Lat", "--lon", "Lon", "--h", "Hell"],
        "xyz": ["--epoch", "2026-11-14", "--xyz", "X", "Y", "Z"],
        "igs20": ["--epoch", "2026-11-14", "--lat", "Lat", "--lon", "Lon", "--h", "Hell"],
    }.items():
        out = tmp_path / f"{name}.csv"
        frame = "IGS20" if name == "igs20" else "ITRF2020"
        r = subprocess.run([sys.executable, str(PPP), "--frame", frame, "--in", str(src), "--out", str(out), *extra],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        lines = out.read_text(encoding="utf-8").splitlines()
        assert lines[0].startswith("# source") and "ETRF2000" in lines[0] and "EPSG:7931" in lines[0]
        outs[name] = dict(zip(lines[1].split(";"), lines[2].split(";")))
    ref = outs["geo_date"]
    for rec in outs.values():
        for k, tol in (("lat_etrf2000", 1e-8), ("lon_etrf2000", 1e-8), ("h_etrf2000", 2e-4)):
            assert abs(float(rec[k]) - float(ref[k])) < tol, (k, rec[k], ref[k])
    assert 1.0 < float(np.hypot(float(ref["dN_m"]), float(ref["dE_m"]))) < 1.12
    assert ref["id"] == "1" and "Hell" in ref   # input columns kept


def test_ppp_requires_epoch(tmp_path):
    src = tmp_path / "ppp.csv"
    src.write_text("lat,lon,h\n45,25,100\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(PPP), "--frame", "ITRF2020", "--in", str(src), "--out", str(tmp_path / "o.csv")],
                       capture_output=True, text=True)
    assert r.returncode != 0 and "epoch" in r.stderr


def test_ppp_rejects_bad_epoch():
    mod = load(PPP)
    assert abs(mod.decimal_year("2026-07-02T12:00:00") - 2026.5) < 0.001
    assert mod.decimal_year("2026,5") == 2026.5
    for bad in ("26.9", "2026-13-01", "yesterday"):
        with pytest.raises(ValueError):
            mod.decimal_year(bad)


@needs_pyproj
def test_ppp_st70_chain_uses_ro_transform(tmp_path, monkeypatch):
    """--st70 hands ETRF2000 lat/lon/h to ro_transform.to_st70 (stubbed: no grid needed)."""
    mod = load(PPP)
    seen = {}

    class Stub:
        @staticmethod
        def load(grid):
            seen["grid"] = grid
            return object(), "test"

        @staticmethod
        def to_st70(t, lat, lon, h):
            seen["in"] = (lat[0], lon[0], h[0])
            return np.array([1.0]), np.array([2.0]), np.array([3.0])

    monkeypatch.setattr(mod, "load_ro_transform", lambda: Stub)
    src = tmp_path / "ppp.csv"
    src.write_text("lat,lon,h\n44.4268,26.1025,120.0\n", encoding="utf-8")
    out = tmp_path / "st70.csv"
    mod.main(["--frame", "ITRF2020", "--epoch", "2026.9", "--in", str(src), "--out", str(out), "--st70", "--grid", "G.spg"])
    exp = mod.FIXTURE["Bucuresti 2026.9"][1]
    assert seen["grid"] == "G.spg"
    assert np.allclose(seen["in"], exp, atol=1e-9)
    text = out.read_text(encoding="utf-8")
    assert "ROMGEO grid test" in text and "N_X" in text
    assert mod.RO_TRANSFORM.exists(), "ro_transform.py moved: update RO_TRANSFORM"


@needs_grid
@needs_pyproj
def test_ppp_to_st70_with_romgeo(tmp_path):
    """End to end: ITRF2020 PPP -> ETRF2000 -> Stereo 70 equals ro_transform on the ETRF2000 point."""
    rt = load(ROOT / "skills/ro-coordinates-datums/scripts/ro_transform.py")
    t, _ = rt.load(GRID)
    exp = rt.to_st70(t, *[[v] for v in load(PPP).FIXTURE["Bucuresti 2026.9"][1]])
    src = tmp_path / "ppp.csv"
    src.write_text("lat,lon,h\n44.4268,26.1025,120.0\n", encoding="utf-8")
    out = tmp_path / "st70.csv"
    r = subprocess.run([sys.executable, str(PPP), "--frame", "ITRF2020", "--epoch", "2026.9", "--in", str(src),
                        "--out", str(out), "--st70", "--grid", GRID], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    lines = [ln for ln in out.read_text().splitlines() if not ln.startswith("#")]
    rec = dict(zip(lines[0].split(","), lines[1].split(",")))
    assert abs(float(rec["N_X"]) - exp[0][0]) < 0.001
    assert abs(float(rec["E_Y"]) - exp[1][0]) < 0.001
    assert abs(float(rec["H_MN75"]) - exp[2][0]) < 0.001
