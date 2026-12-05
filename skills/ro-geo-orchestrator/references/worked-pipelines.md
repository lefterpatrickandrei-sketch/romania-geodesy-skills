# Worked pipelines

Filled-in examples of the `SKILL.md` template. UAT names and numbers are
illustrative; replace them with the real job. Every stage ends with a check.

## A. GNSS survey → cadastral documentation (sporadic, one parcel)

```
## Pipeline: dezmembrare parcel 2 lots — UAT <name> (SIRUTA <code>)
1. Data inventory → ro-geodata-sources → register.csv
   check: e-Terra extract (.cgxml) and orthophoto listed with date, licence, CRS
2. GNSS/control → ro-gnss-rompos → etrs89_points.csv (RO_VRS_MSM5)
   check: all boundary points fixed in 2 independent sessions; session RMS
   E/N ≤ a few cm; ≥ 1 official mark occupied, residuals reported
3. Transform → ro-coordinates-datums → st70_mn75.csv
   check: ro_transform.py --selftest passes; control mark residual against its
   official Stereo 70 value; grid version in the header
4. Processing → QGIS MCP → lots.gpkg (EPSG:3844)
   check: polygons valid; sum of lot areas = parent area within the rounding
   rule; no slivers against neighbours from the e-Terra extract
5. Cadastre QA/export → ro-cadastre-ancpi → ID.cgxml, DXF
   check: cgxml_inspect.py exits 0; axis order confirmed; no personal data in logs
Success criterion: the authorized person compares measured vs act area and
signs the documentation.
Open questions: boundary interpretation where the fence and the act disagree.
```

Notes: e-Terra is evidence, not truth (invariant 2, 3). If the measured area
differs from the act, report the difference and the article that governs it;
the decision is the authorized person's.

## B. "Why are my points 30 cm off e-Terra?"

```
## Pipeline: diagnose offset vs e-Terra — UAT <name>
1. Inventory → ro-geodata-sources → register.csv
   check: e-Terra layer date and source listed
2. Transformation audit → ro-coordinates-datums
   check: which tool made the Stereo 70 values? re-run with ROMGEO and
   --compare-proj; if the offset matches the 7-param deviation, that is the cause
3. Axis/epoch audit → ro-coordinates-datums + ro-gnss-rompos
   check: --locate on one point; frame/epoch of the GNSS input (PPP ≈ 1 m)
4. Report → orchestrator
   check: offset explained by a measured number, or listed as unexplained
Success criterion: the cause is named with a number that reproduces it.
```

A remaining offset after ROMGEO may be in e-Terra itself (old digitized
parcels). Do not "fix" survey data to match e-Terra.

## C. DTM and drainage for a commune

```
## Pipeline: DTM + streams — UAT <name> (SIRUTA <code>)
1. Inventory → ro-geodata-sources → register.csv
   check: LAKI II/III coverage for the UAT; licence attribution text copied;
   UAT limit from data.gov.ro (OGL-ROU-1.0)
2. Elevation → geoai:point-cloud-lidar (if LAS) or LAKI MNT tiles → dtm.tif
   check: CRS EPSG:3844; heights in MN75 (no ~35 m offset at a known mark);
   tile seams checked on a hillshade
3. Hydrology → geoai:terrain-hydrology → streams.gpkg, catchments.gpkg
   check: conditioned DEM; streams overlay ANAR network within expected offset
4. Map → geoai:cartography-geoviz → map.pdf
   check: CRS, datum, sources and licences in the map frame
Success criterion: client reviews streams against field knowledge.
Open questions: ANAR data reuse terms for the deliverable.
```

## D. Vectorize buildings from orthophoto, with honest evaluation

```
## Pipeline: building footprints — UATs <A, B, C>
1. Inventory → ro-geodata-sources → register.csv
   check: orthophoto year/resolution; label source (e-Terra BU.ETERRA) and date
2. Split → geoai:ml-experiment-standards → split.gpkg
   check: held-out UAT C never seen in training; labels kept out of the
   inference input folder
3. Model → geoai:geo-deep-learning → footprints.gpkg (EPSG:3844)
   check: IoU/F1 reported per zone, on UAT C only
4. Cadastre QA → ro-cadastre-ancpi
   check: footprints flagged where they differ from registered buildings;
   output is a review layer, not a cadastre update
Success criterion: metrics on the held-out UAT, and a review list for a human.
```

Label caveat: e-Terra buildings are incomplete and of mixed age, so metrics
against them measure agreement with the register, not ground truth.

## E. Base map for a UAT while ANCPI services are down

```
## Pipeline: base map — UAT <name> (SIRUTA <code>)
1. Inventory → ro-geodata-sources → register.csv
   check: each service tested today; fallbacks for the ones that fail
   (data.gov.ro UAT limits, OSM, cached orthophoto with its date)
2. Assemble → QGIS MCP → basemap.qgz (project CRS EPSG:3844)
   check: every layer in the register; CRS per layer
3. Map → geoai:cartography-geoviz → basemap.pdf
   check: source and date per layer in the legend
Success criterion: every layer traceable to a register row.
Open questions: which layers must wait for ANCPI services to return.
```
