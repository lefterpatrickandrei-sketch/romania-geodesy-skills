"""Download the official ROMGEO grid for local tests and the skill scripts (Windows, Linux, macOS).

The grid belongs to Centrul National de Cartografie (CNC) and is NOT redistributed by this
repository (metadata licence label: CC BY-ND 4.0). This script fetches it from CNC's own
repository into a per-user folder outside the repo, checks its SHA-256 and prints the path.

  python scripts/fetch_grid.py                 # download to the default folder (if missing)
  python scripts/fetch_grid.py --dir D:\\grids  # another folder
  python scripts/fetch_grid.py --print-path    # only print where the grid is expected

Default folder (the same one the installers use):
  Windows        %LOCALAPPDATA%\\romgeo
  Linux / macOS  $XDG_DATA_HOME/romgeo, else ~/.local/share/romgeo

tests/conftest.py finds the grid there, so `pytest` runs the ROMGEO tests without ROMGEO_GRID.
Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

VERSION = "25.09"
FILENAME = f"rom_grid3d_{VERSION}.spg"
URL = f"https://raw.githubusercontent.com/cartografie-ro/romgeo-grid/main/grids/{VERSION}/{FILENAME}"
# SHA-256 of the 25.09 file as published by CNC, checked 2026-12-05. A mismatch means CNC
# replaced the file in place: verify the change upstream before updating this value.
SHA256 = "8b8d2e6631eee008c74eeadd4214073d5f8d030ef314a6fa7d91df98112db0d4"
ATTRIBUTION = "RomGEO Densified transformation Grid by Centrul National de Cartografie (CC BY-ND 4.0)"


def default_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    else:
        base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "romgeo"


def default_grid() -> Path:
    return default_dir() / FILENAME


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(target: Path) -> Path:
    if target.exists():
        if sha256(target) == SHA256:
            return target
        sys.exit(f"{target} exists but its SHA-256 does not match grid {VERSION}. "
                 "Delete it and run again.")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".part")
    os.close(fd)
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "romania-geodesy-skills/fetch_grid"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            while chunk := r.read(1 << 16):
                f.write(chunk)
        got = sha256(Path(tmp))
        if got != SHA256:
            sys.exit(f"SHA-256 mismatch for {URL}\n  expected {SHA256}\n  got      {got}\n"
                     "The upstream file changed. Check https://github.com/cartografie-ro/romgeo-grid "
                     "before updating SHA256 in this script.")
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return target


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dir", type=Path, help=f"folder for the grid (default: {default_dir()})")
    p.add_argument("--print-path", action="store_true", help="print the expected grid path and exit")
    a = p.parse_args()
    target = (a.dir or default_dir()) / FILENAME
    if a.print_path:
        print(target)
        return
    grid = fetch(target)
    print(f"ROMGEO grid {VERSION}: {grid}")
    print(f"Attribution: {ATTRIBUTION}")
    if a.dir:
        set_cmd = (f'$env:ROMGEO_GRID = "{grid}"' if os.name == "nt" else f'export ROMGEO_GRID="{grid}"')
        print(f"Not the default folder, so set the variable before pytest:  {set_cmd}")
    else:
        print("pytest finds the grid here automatically; ROMGEO_GRID is optional.")


if __name__ == "__main__":
    main()
