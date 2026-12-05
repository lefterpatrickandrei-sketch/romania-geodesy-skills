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
