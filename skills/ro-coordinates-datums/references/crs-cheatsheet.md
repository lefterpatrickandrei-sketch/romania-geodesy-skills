# Romanian CRS cheat sheet

## Codes

| What | EPSG | Notes |
|---|---|---|
| Stereo 70 (projected) | 3844 | `+proj=sterea +lat_0=46 +lon_0=25 +k=0.99975 +x_0=500000 +y_0=500000 +ellps=krass` (PROJ 9.8 export, **no datum shift**). Axis order X(north), Y(east). |
| Pulkovo 1942(58) geographic | 4179 | Base CRS of Stereo 70 |
| ETRS89 geographic 2D | 4258 | Use when the national realization code isn't available |
| ETRS89-ROU [ETRF2000] | 11119 (2D), 11113 (3D), 11112 (geocentric) | Datum EPSG:1440, anchor epoch 2000. Missing in PROJ 9.8.1's bundled DB (checked 2026-12-05) |
| Black Sea 1975 / "Constanta height" | 5781 | Vertical, normal heights |
| Pulkovo 1942(58) → ETRS89 (4) | 15994 | 7-param, coordinate-frame rotation, "ANCPI-Rom 2008", EPSG scope "3 m level", consistent with Transdat v3.0 to < 0.5 m |
| Pulkovo 1942(58) → WGS 84 (19) | 15995 | Same values as 15994, WGS 84 ≈ ETRS89 assumed |
| Pulkovo 1942(58) → ETRS89 (3) | 15993 | Withdrawn ("ANCPI-Rom 2007", Transdat v2.0 to < 10 m) |
| Constanta → EVRF2019 (1) | 9583 | European height link, not for national deliverables |

## Numbers measured with ROMGEO grid 25.09 (2026-12-05)

| Place | lat, lon, h_ell | N_X | E_Y | H_MN75 | ζ = h − H | 7-param error |
|---|---|---|---|---|---|---|
| București | 44.4268, 26.1025, 120 | 325 824.537 | 587 904.095 | 84.423 | 35.58 | 0.26 m |
| Cluj-Napoca | 46.7712, 23.6236, 400 | 586 651.370 | 395 015.474 | 359.381 | 40.62 | 0.28 m |
| Constanța | 44.1598, 28.6348, 40 | 302 089.309 | 790 822.871 | 6.192 | 33.81 | 0.12 m |
| Iași | 47.1585, 27.6014, 100 | 632 037.405 | 697 337.942 | 67.601 | 32.40 | 0.33 m |
| Timișoara | 45.7489, 21.2087, 130 | 479 134.112 | 205 238.724 | 86.928 | 43.07 | 0.79 m |
| Brașov | 45.6427, 25.5887, 650 | 460 497.072 | 546 004.323 | 611.751 | 38.25 | 0.09 m |

"7-param error" = horizontal distance between PROJ's default 4258→3844 path
(EPSG:15994) and ROMGEO. The points are illustrative city coordinates, not
geodetic marks.

## Stereo 70 value ranges

Projecting a box around Romania gives N ≈ 233 000–766 000 and
E ≈ 117 000–884 000. **The ranges overlap**, so the size of a number doesn't tell
you whether it's X or Y.

## Axis-order glossary

| Source | First number | Second number |
|---|---|---|
| EPSG:3844 definition, Romanian surveying ("X, Y") | North | East |
| QGIS / shapefile / GeoPackage / DXF geometry | East | North |
| TopoLT/text coordinate inventories (`Nr, X, Y, Z`) | usually North | East. Check the header (`X_Nord, Y_Est`) |
| ANCPI CGXML v3.0 `<Points>` (1 file inspected) | **East** (X) | **North** (Y). Verify per file |
| ROMGEO Python API | `etrs_to_st70(lat, lon, h, e, n, H)`: output **e first, then n** | |

## Height glossary

- `h` / ellipsoidal: GNSS raw, GRS80, ETRS89.
- `H` / MN75 / "cotă Marea Neagră 1975": normal height, used in plans and DTMs.
- `ζ` / height anomaly / "cvasigeoid": h − H. ROMGEO grid `geoid_heights`.
- EGM2008 / EGM96 geoid undulation: global model, **not** the national quasigeoid.
