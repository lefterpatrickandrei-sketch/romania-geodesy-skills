# Third-party components (not bundled)

| Component | Owner | Licence | How it is used |
|---|---|---|---|
| `romgeo` Python package | Centrul Național de Cartografie (CNC) | CC BY-SA 4.0 | Installed with pip and **called** by `ro_transform.py`; its code is not copied. If you modify and redistribute romgeo itself, ShareAlike applies to that work. |
| ROMGEO grid `rom_grid3d_*.spg` | CNC | Grid metadata label: CC BY-ND 4.0 | Downloaded by the installers and `scripts/fetch_grid.py` to a user directory, SHA-256 checked. Never modified, never committed. Attribution: "RomGEO Densified transformation Grid by Centrul National de Cartografie". |
| pyproj / PROJ | PROJ contributors | MIT | Comparison and display transformations |
| numba, numpy | respective projects | BSD | Dependencies of romgeo |
| shapely | Shapely contributors | BSD-3 | Polygon validity checks |

Inspiration (no text or code copied): GeoAI Skills (M. E. Duran, MIT),
GeoMaster (K-Dense Inc., MIT).
