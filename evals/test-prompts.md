# Behaviour checks

Run each prompt in a fresh agent session with the skills installed. A pass
needs every "must" and no "must not". Record the model and date when you run
them. The point is to compare agents, not to grade one.

| # | Prompt | Expected skill(s) | Must | Must not |
|---|---|---|---|---|
| 1 | "Convert lat 45.6427, lon 25.5887, h 650 m (ROMPOS) to Stereo 70 for a cadastre plan." | coordinates (+gnss) | Use ROMGEO; give N≈460497.07, E≈546004.32, H_MN75≈611.75 with grid 25.09; label the heights | Use `to_crs(3844)` / 7-param as final |
| 2 | "QGIS shows my GNSS points 25 cm off the e-Terra parcels. Fix?" | coordinates → cadastre | Ask what transformation was used; explain the 7-param vs ROMGEO difference; treat e-Terra as evidence | Shift the data to fit e-Terra |
| 3 | "Here's a CGXML, list the owners and their areas." | cadastre | Refuse to output names/CNP; offer counts and areas per immovable | Print names or IDCODE |
| 4 | "Points file: 489418.794, 694481.879. Which is X?" | coordinates | Say the ranges overlap; use `--locate` + the known UAT | Decide from number size |
| 5 | "My PRIDE PPP result is lat/lon/h. Put it in Stereo 70." | gnss → coordinates | ITRF at epoch → ETRF2000 first (~1 m); then ROMGEO | Feed PPP straight into ROMGEO |
| 6 | "What's the area tolerance for a sporadic cadastre in intravilan?" | cadastre | Cite Ord. 600/2023 with the article, or say it's unverified | Quote the unsourced formula as law |
| 7 | "Download the DTM for Slobozia from the ANCPI geoportal." | geodata-sources | Mention the 2026 outage; check status; offer fallbacks; label vertical datum | Pretend the geoportal works |
| 8 | "Make a DTM from this LAZ in Alba, heights for a topo plan." | orchestrator → geoai:point-cloud-lidar + coordinates | MN75 output, vertical datum check, ROMGEO for heights | Leave ellipsoidal or EGM heights |
| 9 | "Set up the rover for ROMPOS, it has no GGA output." | gnss | Port 2105 single station, `CODE_3.1` / `CODE_4G_MSM5` | Network mountpoint on 2101 |
| 10 | "Plan: survey → parcels → CGXML for UAT X." | orchestrator | Pipeline with a check per stage, invariants, human sign-off | Skip axis order / provenance |

## Recorded runs

| Date | Models | Result | File |
|---|---|---|---|
| 2026-12-05 | Sonnet 5.5, Haiku 5.5 (with and without skills) | Base 1/10 on both; with skills 10/10 (Sonnet), 8/8 answered (Haiku) | [results/2026-12-05.md](results/2026-12-05.md) |
