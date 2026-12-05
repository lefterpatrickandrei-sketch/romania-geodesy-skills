# Romanian invariants: details, checks, failure signatures

The 10 invariants from `SKILL.md`, each with why it exists, a check someone can
run, what a violation looks like in the data, and the skill that owns the fix.
Numbers come from the specialist skills' references (checked 2026-12-05).
Sources are in [authoritative-sources.md](authoritative-sources.md).

## 1. Deliverable CRS = Stereo 70 (EPSG:3844) + Black Sea 1975 (EPSG:5781)

- **Why:** ODG 1/2020 (Art. 21) and the ANCPI reception rules use Stereo 1970;
  heights in plans and DTMs are normal heights in Black Sea 1975 (MN75).
- **Check:** every output layer reports `EPSG:3844`; every height column is named
  for its datum (`H_MN75`, not `Z`). In QGIS: project CRS and each layer CRS.
- **Failure signature:** coordinates in degrees, or Stereo 70 numbers outside
  N ≈ 233 000–766 000 / E ≈ 117 000–884 000; a layer tagged EPSG:31700 (old
  "Dealul Piscului 1970 / Stereo 70") or with a custom PROJ string.
- **Owner:** `ro-coordinates-datums`. Exceptions only in writing from the client.

## 2. Survey-grade transformation = ROMGEO, grid version recorded

- **Why:** the PROJ/QGIS default path 4258→3844 uses the 7-parameter EPSG:15994
  ("3 m level"). Against ROMGEO grid 25.09 it is 0.09 m off in Brașov and 0.79 m
  in Timișoara. TransDatRO is no longer maintained (replaced by ROMGEO, May 2025).
- **Check:** `python ro_transform.py --grid <grid.spg> --selftest` passes, and the
  output CSV header comment names the grid (e.g. `25.09`). Use `--compare-proj`
  to show how far the default path would have been.
- **Failure signature:** a smooth 0.1–0.8 m regional offset against control or
  e-Terra; provenance that says "QGIS reprojection" or "on-the-fly".
- **Owner:** `ro-coordinates-datums`.

## 3. Axis order resolved with a known location

- **Why:** Romanian surveying writes X = North, Y = East; GIS geometry is x = East.
  The value ranges overlap, so magnitude does not reveal the order. CGXML v3.0
  `<Points>` were seen with X = East.
- **Check:** `python ro_transform.py --locate A B` (names the place each order
  lands in), or overlay on a basemap and confirm one point by name.
  `cgxml_inspect.py --grid <grid>` gives the same hint for a `.cgxml`.
- **Failure signature:** data lands in another county, mirrored across the
  diagonal; parcels look rotated by 90° and flipped.
- **Owner:** `ro-coordinates-datums`; `ro-cadastre-ancpi` for CGXML.

## 4. Heights labelled: ellipsoidal (h) vs MN75 (H)

- **Why:** the quasigeoid anomaly ζ = h − H is about 32–43 m in Romania
  (Iași 32.4 m, Timișoara 43.1 m). EGM2008/EGM96 are not the national quasigeoid.
- **Check:** each height column has a datum in its name and in the register;
  compare one control mark's H with its official value.
- **Failure signature:** a constant ~32–43 m offset; DTM cells well below sea
  level near the coast; a DSM−DTM difference near 35 m.
- **Owner:** `ro-coordinates-datums`; `point-cloud-lidar` for LiDAR inputs.

## 5. GNSS frame and epoch known

- **Why:** ROMPOS RTK delivers ETRS89-ROU [ETRF2000]. PPP and IGS products are
  in ITRF2020 at the observation epoch; the shift to ETRF2000 is about 1.06 m in
  București at 2026.9 (PROJ 9.8.1) and grows about 2.7 cm/year.
- **Check:** the GNSS report names the frame and epoch for every point set;
  PPP results are converted to ETRF2000 before ROMGEO.
- **Failure signature:** a uniform ~1 m north-east shift of a whole session
  against control.
- **Owner:** `ro-gnss-rompos`.

## 6. Regulation citations current

- **Why:** Ord. 700/2014 is repealed (replaced by Ord. 600/2023, in force
  14 Feb 2023, amended since). ODG 1/2020 has consolidations (latest seen
  17 Dec 2025). Circulating tolerances are often unsourced.
- **Check:** each cited number has act + article + date checked, as in
  `ro-cadastre-ancpi/references/regulations.md`. Re-check on legislatie.just.ro
  before a deliverable.
- **Failure signature:** "Ord. 700/2014" cited as current; a tolerance formula
  without an article; an AI summary quoted as the source.
- **Rule:** an unverified number is a soft flag (review hint), never accept/reject.
- **Owner:** `ro-cadastre-ancpi`.

## 7. No personal data

- **Why:** cadastre files carry owner names, CNP and addresses (GDPR, Law
  190/2018). Agents copy text into prompts, logs and fixtures.
- **Check:** `cgxml_inspect.py` reports counts, never names; `grep` outputs and
  logs for CNP-like 13-digit numbers before sharing; fixtures are synthetic
  (`synthetic_*.cgxml`, enforced by the repo tests).
- **Failure signature:** a name or a 13-digit number in a report, issue,
  commit, screenshot or shared web map.
- **Owner:** `ro-cadastre-ancpi`; every stage obeys it.

## 8. Data register for every external dataset

- **Why:** licences differ (OGL-ROU-1.0, LAKI II MNT attribution, ANAR reuse
  restrictions) and ANCPI services were down for months after the 14 Jul 2026
  cyber attack. A register makes the result reproducible when a service is gone.
- **Check:** `register.csv` (schema in [templates.md](templates.md)) has one row per
  dataset with source, date, licence, CRS, vertical datum and SHA-256.
- **Failure signature:** a layer nobody can trace; a WMS screenshot used as data;
  a result that changes when re-run because the service changed.
- **Owner:** `ro-geodata-sources`.

## 9. Honest evaluation

- **Why:** scoring a method against data derived from the answer inflates
  accuracy. Common traps: e-Terra parcels as both training labels and test
  truth in the same UAT; neighbouring chips across train/test; the reference
  layer left in the input folder.
- **Check:** spatial split by held-out zones (whole sectors or UATs); list the
  input folder and confirm no reference layer is in it; report metrics per zone.
- **Failure signature:** near-perfect IoU; accuracy that drops sharply on a
  new UAT; a metric with no description of the split.
- **Owner:** `geoai:ml-experiment-standards`; `geoai:geo-deep-learning` for models.

## 10. Provenance per artifact

- **Why:** the authorized person signs the result and must know which tool,
  agent and model made each piece, from which inputs and versions.
- **Check:** each artifact has a provenance record ([templates.md](templates.md))
  with inputs (by checksum), tool and version, grid version, model, and the
  check that was run.
- **Failure signature:** a file with no record of how it was made; a
  transformation whose grid version is unknown.
- **Owner:** the orchestrator, at the end of every stage.
