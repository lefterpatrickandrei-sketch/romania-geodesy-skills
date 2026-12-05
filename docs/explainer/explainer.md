# Romania Geodesy Skills: what the repository does

Writing standard: ASD-STE100 Simplified Technical English (STE).
Target: 80 % or more of the sentences obey the automatic STE checks.
Each fact in square brackets, for example [F5], is in the fact list at the end.

## 1. The problem

An AI agent can write good GIS code.
But the agent does not know the Romanian rules.
Thus, the agent makes errors that are difficult to see.

The agent makes three typical errors:

1. The agent uses the default transformation in PROJ or QGIS.
   This transformation has 7 parameters [F9].
   In Romania, the result is 0.09 m to 0.79 m from the official result [F5].
2. The agent writes GNSS heights as plan heights.
   GNSS gives ellipsoidal heights.
   Romanian plans use Black Sea 1975 heights.
   The difference is 32.4 m to 43.1 m [F6].
3. The agent mixes the axes.
   In Stereo 70, the first axis (X) points to the north [F2].
   In GIS files, the first value (x) points to the east.
   One real cadastral XML file also used X for the east [F12].

The plan looks correct, but the coordinates are wrong.
A cadastral plan with these errors does not pass the reception at the cadastre office.

## 2. The solution

The repository gives the agent five skills.
A skill is a folder with rules, references and scripts.
The agent reads the skill before it does the task.

The correct procedure for one GNSS point has six steps:

1. Make sure that the GNSS result is in ETRS89 (ETRF2000).
   If the result comes from PPP, change it from ITRF to ETRF2000 first.
   In București, this change is approximately 1.06 m [F8].
2. Use ROMGEO for the transformation to Stereo 70.
   ROMGEO is the official tool [F3]. The grid version is 25.09 [F4].
3. Get the Black Sea 1975 height from the same ROMGEO calculation.
4. Find the axis order with a point at a known location.
5. Do the transformation in the two directions.
   The return error must be less than 1 mm. The measured error is approximately 0.13 mm [F7].
6. Record the tool, the grid version and the control point results.

## 3. The contents of the repository

The repository has five skills [F13]:

| Skill | Function |
|---|---|
| ro-geo-orchestrator | It plans the task and sends each step to the correct skill. |
| ro-coordinates-datums | It controls coordinate systems, heights and ROMGEO. |
| ro-gnss-rompos | It controls GNSS work with ROMPOS [F10]. |
| ro-cadastre-ancpi | It controls cadastral files and the regulations [F11]. |
| ro-geodata-sources | It finds Romanian data and the data licences [F15]. |

Two scripts do the calculations:

- ro_transform.py does the ROMGEO transformation and a self-test.
- cgxml_inspect.py examines a cadastral XML file. It does not show personal data.

Ten automatic tests examine the scripts and the skills [F13].
The repository has the Apache-2.0 licence [F14].

## 4. How to use the repository

1. Clone the repository from GitHub.
2. On Windows, run install.ps1 with the -CreateVenv option.
3. Start your agent again.
4. Give a Romanian task to the agent.
5. Make sure that the agent gives the tool name and the grid version.

The licensed surveyor makes the decisions and signs the documents.
The skills only prepare, examine and identify problems.

## 5. Glossary

| Term | Meaning |
|---|---|
| Stereo 70 | The Romanian plane coordinate system for cadastre (EPSG:3844) [F1]. |
| ETRS89 | The European coordinate system that GNSS receivers use in Romania. |
| ETRF2000 | The version of ETRS89 that Romania uses. |
| ITRF | The global coordinate system of PPP results. It moves relative to Europe. |
| Black Sea 1975 (MN75) | The Romanian height system. It uses normal heights. |
| Ellipsoidal height | The height above the GRS80 ellipsoid. GNSS gives this height. |
| Height anomaly (ζ) | The ellipsoidal height minus the Black Sea 1975 height. |
| ROMGEO | The official Romanian transformation tool and grid from CNC. |
| TransDatRO | The old transformation tool. CNC does not maintain it now. |
| 7-parameter transformation | A simple datum shift. PROJ and QGIS use it by default. |
| PPP | Precise Point Positioning. It gives a position without a local base station. |
| ROMPOS | The Romanian network of permanent GNSS stations. |
| CGXML | The XML file for systematic cadastre from ANCPI. |
| Agent skill | A folder with a SKILL.md file that an AI agent reads before a task. |

## 6. Fact list

| ID | Fact | Source | Verification |
|---|---|---|---|
| F1 | Stereo 70 is EPSG:3844: oblique stereographic, origin 46° N 25° E, scale 0.99975, false easting and northing 500 000 m. | EPSG registry through PROJ 9.8.1 | Automatic |
| F2 | EPSG:3844 has the axis order X (north), Y (east). | PROJ 9.8.1 | Automatic |
| F3 | ROMGEO replaced TransDatRO as the official tool in May 2025. | rompos.ro, download page (2026-12-05) | Manual (web) |
| F4 | The ROMGEO grid version 25.09 has the release date 2025-10-20. | cartografie-ro/romgeo-grid, metadata.json | Automatic (grid file) and manual (metadata) |
| F5 | PROJ default (EPSG:15994) is 0.09 m to 0.79 m from ROMGEO at 7 test points. | Calculation with romgeo and pyproj | Automatic |
| F6 | The height anomaly is 32.4 m (Iași) to 43.1 m (Timișoara). | Calculation with ROMGEO 25.09 | Automatic |
| F7 | The ETRS89 → Stereo 70 → ETRS89 return error is approximately 0.13 mm (maximum of 5 test points). | Calculation with ROMGEO 25.09 | Automatic |
| F8 | ITRF2020 → ETRF2000 in București at epoch 2026.9 is approximately 1.06 m. | Calculation with PROJ 9.8.1 | Automatic |
| F9 | EPSG:15994 is a 7-parameter transformation with an accuracy of 3 m. | EPSG registry through PROJ | Automatic |
| F10 | The ROMPOS caster is rtk.rompos.ro: port 2101 (network) and port 2105 (single stations). | rompos.ro, real-time products (2026-12-05) | Manual (web, changes) |
| F11 | Order 600/2023 replaced Order 700/2014 on 14 February 2023. | Press and legal sources (2026-12-05) | Manual (web) |
| F12 | One real CGXML export had X as easting. | Local inspection, 2026-12-05 | Manual (private file) |
| F13 | The repository has 5 skills and 10 tests. | Repository files | Automatic |
| F14 | The repository licence is Apache-2.0. | LICENSE file | Automatic |
| F15 | The ANCPI geoportal was offline from 14 July 2026 to at least mid-November 2026. | Romanian press (2026-12-05) | Manual (web, changes) |
