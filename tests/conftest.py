"""Find the ROMGEO grid for the transformation tests.

Order: the ROMGEO_GRID variable, then the default folder of scripts/fetch_grid.py and the
installers. If ROMGEO_REQUIRE_GRID=1 (set in CI), a missing grid or romgeo package is an
error instead of a silent skip.
"""
import importlib.util
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("fetch_grid", ROOT / "scripts" / "fetch_grid.py")
fetch_grid = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fetch_grid)

if not os.environ.get("ROMGEO_GRID") and fetch_grid.default_grid().exists():
    # test_skills.py reads the variable at import; subprocesses inherit it.
    os.environ["ROMGEO_GRID"] = str(fetch_grid.default_grid())


def pytest_sessionstart(session):
    if os.environ.get("ROMGEO_REQUIRE_GRID") != "1":
        return
    grid = os.environ.get("ROMGEO_GRID")
    if not (grid and Path(grid).exists()):
        raise pytest.UsageError("ROMGEO_REQUIRE_GRID=1 but no grid: run `python scripts/fetch_grid.py`")
    if not importlib.util.find_spec("romgeo"):
        raise pytest.UsageError("ROMGEO_REQUIRE_GRID=1 but the romgeo package is not installed")
