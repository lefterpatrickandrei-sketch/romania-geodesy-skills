---
name: ro-coordinates-datums
description: Romanian coordinate systems and transformations. Use whenever coordinates in Romania must be read, checked, converted or reported, including Stereo 70 (EPSG:3844), ETRS89 / ETRS89-ROU, Black Sea 1975 (Marea Neagră 1975, MN75, EPSG:5781) normal heights, the quasigeoid, ROMGEO, TransDatRO, NTv2 grids, Helmert/7-parameter shifts, GNSS-to-Stereo70 conversion, X/Y axis-order confusion, or a "coordinates are off by tens of cm / ~35 m in height" problem. Owns the choice of transformation tool and its accuracy claim; cadastre file content goes to ro-cadastre-ancpi, GNSS field/post-processing to ro-gnss-rompos.
license: Apache-2.0
metadata:
  author: Patrick-Andrei Lefter
  version: "0.1.0"
  last-reviewed: "2026-12-05"
---

# Romanian Coordinates & Datums

Purpose: every Romanian coordinate leaves this skill with its **horizontal CRS,
vertical datum, axis order, transformation tool + grid version and accuracy
class stated**. The recurring failures: **using the generic 7-parameter
EPSG transformation for cadastre** (decimetre errors), **mixing ellipsoidal
and Black Sea 1975 heights** (~32–43 m), and **swapped X/Y**.

## The systems (memorize)

| System | Code | Key facts |
|---|---|---|
| **Stereo 70** (Stereografic 1970) | EPSG:3844 | Datum Pulkovo 1942(58) (EPSG:4179), ellipsoid Krasovsky 1940; oblique stereographic, origin 46°N 25°E, k0 = 0.99975, FE = FN = 500 000 m. **Axis 1 = X = North, axis 2 = Y = East.** Mandatory for cadastre and specialised works. |
| **ETRS89** | EPSG:4258 (2D), national realization **ETRS89-ROU [ETRF2000]** EPSG:11119 (2D) / 11113 (3D) / 11112 (geocentric) | What ROMPOS and GNSS deliver. EPSG 11xxx codes are recent; older PROJ builds don't have them, so fall back to EPSG:4258 and *write the realization in the metadata*. |
| **Black Sea 1975** (Marea Neagră 1975, MN75) | EPSG:5781 "Constanta height" | **Normal** heights over a quasigeoid, not orthometric over a geoid. |
| Stereo 30 București | local | Legacy Bucharest system; ROMGEO/TransDatRO handled it historically. Treat as a separate CRS; never assume it equals Stereo 70. |
| Gauss-Krüger (Pulkovo 1942(58)) | look up | Old topographic maps. Look up the exact EPSG zone code; don't guess. |

Height relation: **H_MN75 = h_ETRS89 − ζ**, where ζ is the height anomaly from
the official quasigeoid grid. Measured with ROMGEO 25.09: ζ ≈ 32 m (Iași) to
≈ 43 m (Timișoara). EGM96/EGM2008 "geoid" heights are **not** MN75 heights.

## Which transformation, for which job

| Rank | Tool | Use for | Accuracy class |
|---|---|---|---|
| 1 | **ROMGEO** (CNC/ANCPI, official since May 2025; grid `rom_grid3d_25.09`, released 2025-10-20) | Cadastre, topography, anything signed. 3D: E/N + MN75 height | Official; uses densified shift grid + quasigeoid 2025.09 |
| 2 | TransDatRO 4.08 | **Only** to reproduce old deliverables made with it. No longer maintained, does not contain the new quasigeoid | Legacy |
| 3 | NTv2 `Stereo70_To_ETRS89_1.gtf` (ShapeTransDatRO, ArcGIS) / controller grids (e.g. `Stereo70_ERTS89A`, `EGG97_QGRJ`) | Vendor software that can't call ROMGEO | Depends on grid version: **record which one** |
| 4 | EPSG:15994 7-parameter (PROJ/QGIS default for 4258→3844) | Web maps, visual overlays, mapping at ≥ 1 m | EPSG scope: "3 m level". Measured vs ROMGEO: **0.09–0.79 m** horizontal difference at 7 test points |

**Hard rule:** pyproj/QGIS "on-the-fly" reprojection between EPSG:4258/4326
and EPSG:3844 silently uses rank 4. It is fine for display. It is **never**
acceptable for coordinates that end up in a cadastral, topographic or
stake-out deliverable. Use `scripts/ro_transform.py` (ROMGEO) instead.

## First contact with any coordinate set

1. **Identify the CRS from metadata**, not from the look of the numbers. In
   Romania, Stereo 70 northings (~230 000–770 000) and eastings
   (~115 000–885 000) **overlap**, so a range check can't tell X from Y.
2. **Resolve the axis order with a known location**: a point whose UAT/SIRUTA,
   address or ROMPOS station sheet is known. Transform both orders and keep the
   one that lands in the right UAT (`ro_transform.py --locate`).
   - Romanian topographic convention: **X = Nord, Y = Est** (EPSG:3844 axis
     order). GIS software (QGIS, shapefile, DXF) stores **x = Easting**.
   - An ANCPI CGXML v3.0 file inspected on 2026-12-05 stored **X = Easting,
     Y = Northing** in `<Points>`. Verify every file. Never assume.
3. **Identify the height type**: ellipsoidal (GNSS raw), MN75 normal, or a
   foreign geoid model. A ~35 m systematic offset means a mix-up, not an error budget.
4. **Record provenance**: source system, tool, **grid version**, date, and who ran it.

## Workflow: ETRS89 (GNSS) → Stereo 70 + MN75

If you installed with `install.ps1 -CreateVenv` (Windows) or `install.sh --venv`
(Linux/macOS), use that environment's Python. The grid path is in the env var
`ROMGEO_GRID`, so `--grid` can be omitted. Manual setup:

```bash
pip install romgeo              # code: CC BY-SA 4.0 (CNC). Grid is NOT bundled.
# grid: https://github.com/cartografie-ro/romgeo-grid/tree/main/grids/latest/
python scripts/ro_transform.py --grid rom_grid3d_25.09.spg \
    --to st70 --in gnss.csv --out st70.csv --lat lat --lon lon --h h_ell
python scripts/ro_transform.py --grid ... --selftest      # regression + roundtrip
```

- Inputs must be ETRS89 (ETRF2000 realization as used by ROMPOS). PPP/IGS
  results are ITRF at the observation epoch → convert to ETRF2000 first with
  ro-gnss-rompos `scripts/ppp_to_etrf2000.py` (its `--st70` option chains into
  `ro_transform.py`). The difference is ≈ 1 m in 2026, not decimetres.
- Output columns: `N_X`, `E_Y`, `H_MN75`, plus a header comment with the grid
  version. Keep the ellipsoidal height column too.
- The reverse direction (`--to etrs`) uses the grid's own inverse parameters.
  The roundtrip must close at the sub-millimetre level; the self-test checks this.

## Workflow: comparing to an old deliverable

1. Ask which tool and version produced it (TransDatRO 4.0x? controller grid?).
2. Recompute with ROMGEO and difference them. Report max/RMS dN, dE, dH.
3. Differences of a few cm are expected between grid generations. Anything
   beyond ~10 cm horizontally points to a wrong tool, datum or axis swap.
   Investigate before blaming the grid.

## QGIS / PROJ usage rules

- Set project CRS to EPSG:3844 for Romanian deliverables.
- When QGIS asks for a datum transformation 4258↔3844, it offers EPSG:15994.
  Accept it only for viewing. Bring survey points into QGIS **already
  transformed with ROMGEO**.
- Never use `+towgs84=` strings copied from the web for deliverables.
  epsg.io shows several historical parameter sets (EPSG:1644, 15993 withdrawn,
  15994, 15997…). They disagree by metres.
- Area and distance are computed in EPSG:3844 (projected, metres) or in a
  local projected CRS. Never in degrees.

## Verification (every job)

- Roundtrip test on a sample: forward + inverse returns to < 1 mm.
- Known-point check: at least one point with official coordinates in both
  systems (ROMPOS station sheet / geodetic mark) reproduces within its stated accuracy.
- Report: CRS in/out, vertical datum in/out, tool + grid version, n points,
  max/RMS residual on control, and which axis order the file used.

## Anti-patterns

- `gdf.to_crs(3844)` on GNSS points → then "validated" against e-Terra. That
  is rank 4 against a rank 1 reference, so the errors are dm-level.
- Writing `Z` without saying ellipsoidal vs MN75.
- Swapping X/Y "because it looked better on the map": find the reason first.
- Mixing grid versions in one deliverable (e.g. controller grid in the field,
  ROMGEO in the office) without documenting both.
- Vendoring the ROMGEO grid or modifying it inside a proprietary repository.
  Its metadata says CC BY-ND (NoDerivatives). Download it, and cite CNC.

## Execution contract

- **Deliverables:** transformed coordinates + a provenance block (CRS, vertical
  datum, axis order, tool, grid version, control residuals).
- **Stop and ask** when the source CRS, vertical datum or axis order can't be
  established from metadata or a known point. Never guess silently.
- **References:** [cheat sheet](references/crs-cheatsheet.md),
  [authoritative sources](references/authoritative-sources.md).
