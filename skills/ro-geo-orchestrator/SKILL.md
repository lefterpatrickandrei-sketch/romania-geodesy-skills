---
name: ro-geo-orchestrator
description: Entry point for multi-step geodesy/GIS work in Romania. Use when a Romanian task spans several stages, e.g. GNSS survey → Stereo 70 → cadastral parcels → DXF/CGXML deliverable, orthophoto/LiDAR → features → cadastre QA, or "build the base map for UAT X", or when it's unclear which RO skill applies. Plans the pipeline, enforces Romanian invariants (Stereo 70 + MN75, ROMGEO, axis order, GDPR, current regulation, ANCPI service status) and routes each stage to ro-coordinates-datums, ro-cadastre-ancpi, ro-autocadastru, ro-gnss-rompos, ro-geodata-sources, generic GeoAI skills, or QGIS MCP for execution.
license: Apache-2.0
metadata:
  author: Patrick-Andrei Lefter
  version: "0.1.0"
  last-reviewed: "2026-12-07"
---

# Romanian Geo Orchestrator

Purpose: plan Romanian geodesy work as **stages with checks**, and make sure
every stage uses the Romanian specialist rules on top of the generic GIS ones.
The geodesist decides and signs. Agents prepare, check and flag.

## Routing

| Stage / problem | Skill | Notes |
|---|---|---|
| CRS, datum, heights, transformations, axis order | `ro-coordinates-datums` | Always first when coordinates cross systems |
| GNSS/RTK/ROMPOS, PPP, RINEX, field QA | `ro-gnss-rompos` | Produces ETRS89 for the step above |
| Cadastre files (.cgxml/.cpxml/.cp), e-Terra, reception rules, owner data | `ro-cadastre-ancpi` | |
| Drawing parcels, buildings and roads from orthophoto + coded topo (autocadastrare) | `ro-autocadastru` | Three drafts, gates, no-harm rule; stops at undecided project rules |
| Which data exists, licence, service status | `ro-geodata-sources` | |
| Generic processing: rasters, LiDAR, DEM, segmentation, statistics, cartography | GeoAI skills (`geoai:*`: point-cloud-lidar, terrain-hydrology, remote-sensing-analysis, geo-deep-learning, cartography-geoviz, postgis-spatial-sql, swe-devops-standards…) | Apply the RO invariants below on top |
| Doing it inside QGIS | QGIS MCP (`qgis` server, 125 tools, one QGIS session at a time) | Project CRS EPSG:3844 |

**Invoke**, don't just name. If your runtime has a skill tool, load each
selected skill before working on its stage. If not, open its `SKILL.md`.

## Romanian invariants (every stage)

Why, how to check and failure signatures: [references/invariants.md](references/invariants.md).

1. **Deliverable CRS = Stereo 70 (EPSG:3844) + Black Sea 1975 (MN75)** unless
   the client says otherwise in writing.
2. **Survey-grade transformation = ROMGEO** with the grid version recorded.
   PROJ/QGIS default 7-parameter = display only (0.1–0.8 m off).
3. **Axis order resolved** with a known location; Romanian X = North.
   GIS x = East. CGXML files may use X = East.
4. **Heights labelled**: ellipsoidal vs MN75. A ~32–43 m offset = mix-up.
5. **GNSS frame and epoch known.** PPP/ITRF → ETRF2000 before ROMGEO (~1 m in 2026).
6. **Regulation citations current** (Ord. 600/2023, ODG 1/2020 consolidated).
   Unverified numbers are soft flags only.
7. **No personal data** (names, CNP, addresses) in outputs, logs, prompts,
   fixtures or shared viewers.
8. **Data register** for every external dataset: source, date, licence, CRS,
   vertical datum, checksum. Assume ANCPI online services can be down.
9. **Honest evaluation**: never score a method against data derived from the
   answer. Keep reference/answer layers out of inputs. Report on held-out zones.
10. **Provenance per artifact**: which tool/agent/model produced it, with what
    inputs and versions.

## Pipeline template

```
## Pipeline: <goal> — UAT <name> (SIRUTA <code>)
1. Data inventory → ro-geodata-sources → register.csv → check: licences + CRS listed
2. GNSS/control → ro-gnss-rompos → etrs89_points.csv → check: fixed, 2 sessions, control residuals
3. Transform → ro-coordinates-datums → st70_mn75.csv → check: ROMGEO selftest + control point
4. Processing → <GeoAI skill / QGIS MCP> → <artifact> → check: <numeric + visual>
5. Cadastre QA/export → ro-cadastre-ancpi → ID.cgxml / DXF / SHP → check: cgxml_inspect clean
Success criterion: <what the authorized person inspects and signs>
Open questions: <scope items for the human>
```

Every stage ends with a check that someone can run. A stage without a check
isn't a stage. Filled-in examples: [references/worked-pipelines.md](references/worked-pipelines.md).

## Common requests → route

| Request | Route |
|---|---|
| "Convert these GNSS points to Stereo 70" | gnss (frame/epoch) → coordinates |
| "Why are my points 30 cm off e-Terra?" | coordinates (tool used? axis?) → cadastre (e-Terra is evidence, not truth) |
| "Check this .cgxml before I upload" | cadastre (+ coordinates for axis order) |
| "DTM for this commune" | geodata-sources (LAKI coverage) → geoai:terrain-hydrology / point-cloud-lidar, heights in MN75 |
| "Vectorize parcels/buildings from orthophoto" | geodata-sources → geoai:geo-deep-learning + ml-experiment-standards (spatial split) → cadastre QA |
| "Fă autocadastrare pe zona X din orto + topo" | geodata-sources → coordinates (CRS check) → ro-autocadastru (D1, D2, D3, gates) → cadastre QA |

## Execution contract

- **Deliverables:** pipeline plan, routed stages, per-stage check results,
  open questions for the human, and a final provenance summary.
- **Stop** for decisions that belong to the authorized person (boundary
  interpretation, legal conflicts, acceptance), and when an invariant can't
  be satisfied.
- **References:** [invariant details and checks](references/invariants.md) ·
  [worked pipelines](references/worked-pipelines.md) ·
  [register and provenance templates](references/templates.md) ·
  [authoritative sources](references/authoritative-sources.md)
