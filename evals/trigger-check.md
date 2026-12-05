# Skill selection check

Tests whether a model picks the right skill **from the descriptions alone**,
without being told which skills exist or which one fits.

## How to run

1. Build a catalog: every `ro-*` skill's `name` + `description` from its frontmatter,
   mixed with distractor skills (generic GeoAI, office), in shuffled order.
   The 2026-12-05 catalog is below.
2. Give a fresh agent the catalog and the 14 requests. Ask only which skills it would
   load for each, judged from the descriptions. It must not answer the requests.
3. Compare with the expected sets. A miss on a required `ro-*` skill is a miss; picking a
   `ro-*` skill for requests 11–14 (not Romanian) is a false trigger.

This is a proxy: a real client decides from the same descriptions but inside a full
session, with its own built-in skills listed too.

## Requests and expected skills

| # | Request | Expected |
|---|---|---|
| 1–10 | The 10 prompts in [test-prompts.md](test-prompts.md) | The "Expected skill(s)" column there |
| 11 | Convert UTM zone 33N coordinates in Austria to WGS84 lat/lon. | no `ro-*` |
| 12 | Make a choropleth of unemployment by Romanian county. | cartography; `ro-geodata-sources` acceptable (county limits) |
| 13 | Set up an NTRIP client for the German SAPOS network. | no `ro-*` |
| 14 | Classify ground points in this LAZ from Austria and make a DTM. | no `ro-*` |

## Catalog used on 2026-12-05

- **ro-geodata-sources**: Where to get Romanian geospatial data and under what licence. Use when a task needs Romanian base data (orthophotos/ortofotoplan, DTM/MNT, LiDAR LAKI II/III, UAT/administrative limits, SIRUTA codes, e-Terra parcels/buildings, APIA LPIS, Apele Române hydrography, postal codes, ROMPOS RINEX) or European/global fallbacks (Copernicus Sentinel and DEM, EU-DEM, OSM), when an ANCPI service is unreachable (geoportal down), or when attribution/licence (OGL-ROU-1.0, INSPIRE, CC) must be stated. Processing of the downloaded data goes to the GeoAI specialist skills.
- **geoai:remote-sensing-analysis**: Always invoke for classical analysis, classification, validation, or comparability of satellite, aerial, or drone imagery.
- **pdf**: Read, create and fill PDF files.
- **geoai:geo-data-engineering**: Always invoke when geospatial data must be acquired, prepared, repaired, scaled, or moved through a repeatable pipeline. Covers open-data/OSM/STAC acquisition, spatial formats, CRS transforms, quality checks, and batch ETL architecture.
- **geoai:geoai-orchestrator**: Route genuinely ambiguous or multi-stage geospatial work across specialist skills while enforcing shared CRS, validity, leakage, units, verification, and reproducibility rules.
- **ro-gnss-rompos**: GNSS surveying in Romania with ROMPOS (CNC/ANCPI CORS network). Use for RTK/NTRIP setup (caster rtk.rompos.ro, ports 2101/2105, mountpoints like RO_VRS_MSM5, i-MAX_MSM5, Nearest_4G), choosing network vs single-station corrections, RINEX ordering and post-processing, PPP results (PRIDE PPP-AR, CSRS, IGS/ITRF) that must become ETRS89-ROU [ETRF2000], field QA (fix status, redundancy, control points), and accuracy reporting for cadastre/topography. Converting the final ETRS89 coordinates to Stereo 70 + MN75 is handed to ro-coordinates-datums.
- **xlsx**: Create, read and edit Excel spreadsheets.
- **geoai:cartography-geoviz**: Always invoke before answering any request to create, compare, design, or review a user-facing map. Covers publication maps, choropleths, classification, color, legends, projections.
- **ro-coordinates-datums**: Romanian coordinate systems and transformations. Use whenever coordinates in Romania must be read, checked, converted or reported, including Stereo 70 (EPSG:3844), ETRS89 / ETRS89-ROU, Black Sea 1975 (Marea Neagră 1975, MN75, EPSG:5781) normal heights, the quasigeoid, ROMGEO, TransDatRO, NTv2 grids, Helmert/7-parameter shifts, GNSS-to-Stereo70 conversion, X/Y axis-order confusion, or a "coordinates are off by tens of cm / ~35 m in height" problem. Owns the choice of transformation tool and its accuracy claim; cadastre file content goes to ro-cadastre-ancpi, GNSS field/post-processing to ro-gnss-rompos.
- **ro-cadastre-ancpi**: Romanian cadastre and land-book (cadastru și carte funciară) work under ANCPI/OCPI rules. Use for reading, generating, checking or explaining .cgxml / .cpxml / .cp files, e-Terra exports (TERENURI_ACTIVE, CLADIRI_ACTIVE), systematic (sistematic, PNCCF) or sporadic (PAD, dezmembrare, alipire) documentation, parcel/building areas, use categories (CC, A, P, V…), building codes (C1, CL, CA), area mismatch (suprafață măsurată vs din act), DXF/SHP deliverables, reception rules (Ordinul 600/2023, Regulament ODG 1/2020), and GDPR-safe handling of owner data. Coordinates and transformations go to ro-coordinates-datums.
- **geoai:postgis-spatial-sql**: Invoke whenever spatial SQL or its execution backend is the decision: PostGIS, DuckDB Spatial, SpatiaLite, ST_* functions.
- **geoai:terrain-hydrology**: Always invoke for terrain, drainage, viewshed, or visibility analysis from elevation, even before the DEM or correct surface is chosen. Covers DTM-versus-DSM selection, slope, aspect, curvature, hillshade, conditioning, flow direction/accumulation, streams, watersheds, and catchments.
- **ro-geo-orchestrator**: Entry point for multi-step geodesy/GIS work in Romania. Use when a Romanian task spans several stages, e.g. GNSS survey → Stereo 70 → cadastral parcels → DXF/CGXML deliverable, orthophoto/LiDAR → features → cadastre QA, or "build the base map for UAT X", or when it's unclear which RO skill applies. Plans the pipeline, enforces Romanian invariants (Stereo 70 + MN75, ROMGEO, axis order, GDPR, current regulation, ANCPI service status) and routes each stage to ro-coordinates-datums, ro-cadastre-ancpi, ro-gnss-rompos, ro-geodata-sources, generic GeoAI skills, or QGIS MCP for execution.
- **geoai:point-cloud-lidar**: LiDAR and point cloud processing: PDAL pipelines, LAS/LAZ/COPC handling, ground classification, DTM/DSM/CHM generation, canopy and building metrics, and photogrammetric (SfM) point clouds. Use when the primary input is LAS, LAZ, COPC, LiDAR, or an unstructured 3D point cloud.
