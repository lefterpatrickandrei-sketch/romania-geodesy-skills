# Authoritative sources: ro-coordinates-datums

Checked 2026-12-05. Before fixing an interface, re-check anything marked *volatile*.

| Topic | Source | Status |
|---|---|---|
| ROMGEO is the official transformation; TransDatRO is no longer maintained (*volatile*) | https://rompos.ro/index.php/download | Says ROMGEO replaced TransDatRO in May 2025 |
| ROMGEO Python library (CC BY-SA 4.0, CNC) | https://github.com/cartografie-ro/romgeo · https://pypi.org/project/romgeo/ | Package 0.1.5; grid not bundled |
| ROMGEO grids (*volatile*) | https://github.com/cartografie-ro/romgeo-grid | Latest 25.09, released 2025-10-20; metadata licence label "CC by-nd 4.0" |
| ROMGEO GUI / API | https://github.com/cartografie-ro/romgeo-table-convert-gui · https://github.com/cartografie-ro/romgeo-api | |
| TransDatRO 4.08 + ShapeTransDatRO NTv2 (legacy) | https://rompos.ro/index.php/download/download/2-software/62-transdatro | 4.08; "does not contain the new quasigeoid" |
| EPSG:3844 definition | https://epsg.io/3844 · EPSG registry | Revision 2024-04-30 (ANCPI) |
| EPSG:15994 7-param | https://epsg.io/15994 | Scope: 3 m level; < 0.5 m vs Transdat v3.0 |
| ETRS89-ROU [ETRF2000] | https://epsg.io/11112 · https://spatialreference.org/ref/epsg/11119/ | National realization, anchor epoch 2000 |
| Constanta height | https://epsg.io/5781 | Romania onshore |
| Black Sea 1975 normal heights and the quasigeoid | FIG 2022 TS06G (Spiroiu, Crișan et al.), "Determination of a New Gravimetric Quasigeoid for Romania" | Background |
| Vendor controller grids (Emlid example: `Stereo70_ERTS89A`, `EGG97_QGRJ_2023`, MN75) | https://docs.emlid.com/reachrs2/reachview-3/countries/romania | Shows which grids controllers ship |
