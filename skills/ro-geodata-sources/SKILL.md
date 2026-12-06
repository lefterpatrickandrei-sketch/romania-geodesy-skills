---
name: ro-geodata-sources
description: Where to get Romanian geospatial data and under what licence. Use when a task needs Romanian base data (orthophotos/ortofotoplan, DTM/MNT, LiDAR LAKI II/III, UAT/administrative limits, SIRUTA codes, e-Terra parcels/buildings, APIA LPIS, Apele Române hydrography, postal codes, ROMPOS RINEX) or European/global fallbacks (Copernicus Sentinel and DEM, EU-DEM, OSM), when an ANCPI service is unreachable (geoportal down), or when attribution/licence (OGL-ROU-1.0, INSPIRE, CC) must be stated. Processing of the downloaded data goes to the GeoAI specialist skills.
license: Apache-2.0
metadata:
  author: Patrick-Andrei Lefter
  version: "0.2.0"
  last-reviewed: "2026-12-05"
---

# Romanian Geodata Sources

Purpose: pick the **right source, in the right CRS, with the licence written
down**, and have a plan B when ANCPI services are offline.

## Status first (*volatile*)

- **ANCPI Geoportal (geoportal.ancpi.ro, INSPIRE WMS/ATOM, MNT download app)
  was reported offline from the 14 July 2026 cyber attack through at least
  mid-November 2026.** Check whether it is back before you build a pipeline on it.
- ANCPI's open-data hub (open-data-ancpi.hub.arcgis.com) was reported to
  publish only administrative limits (Nov 2026).
- e-Terra works again for authorized users (restarted 11–12 Aug 2026). Exports
  come through the OCPI/authorized-person workflow, not public download.

## Catalogue

| Need | Source | CRS / format | Licence / notes |
|---|---|---|---|
| UAT limits | ANCPI on data.gov.ro, newest edition "Unități administrativ-teritoriale 07.03.2024" (SHP; `natCode` = SIRUTA); INSPIRE AU services; open-data hub | read the `.prj` of each download; INSPIRE serves ETRS89 (4258) | **CC BY 4.0** for 2020+ editions (pre-2020: OGL-ROU-1.0). Attribution required |
| SIRUTA codes (UAT/locality IDs) | INS on data.gov.ro, newest "SIRUTA S1 2026" (semi-annual); `SIRSUP` = parent code | CSV, `;` | **CC BY 4.0** for 2022+ editions (2013 file: OGL-ROU-1.0). Join key for CGXML `Address.SIRSUP` |
| Postal codes ↔ SIRUTA | Poșta Română via data.gov.ro | CSV | OGL-ROU-1.0 |
| Orthophoto (historical) | ANCPI: 1:5000 colour, 50 cm, ±1.5 m (2005); 1:1000 colour, 20 cm, ±0.3 m (2003–2008, cities) | WMS / tiles; 1:1000 metadata EPSG:3844 | Viewing via INSPIRE when the geoportal is up |
| DTM LAKI II (Bihor, Arad, Hunedoara, Alba, Mureș, Harghita) | ANCPI geoportal MNT download app | **EPSG:3844**, ASCII grid tiles | Open licence (OGL-ROU-1.0 adapted). Cite "Date realizate de ANCPI" + www.geoportal.gov.ro |
| DTM/DSM LAKI III (~50 000 km²; e.g. zone A Caraș-Severin, Gorj, Mehedinți, Dolj; zone B Suceava, Neamț, Bacău, Vrancea) | ANCPI/CNC (ancpi.ro/laki3) | check | Check the access terms per dataset |
| Community LiDAR viewer | RO-LiDAR GeoQuickView (arXiv 2606.08876) | hillshades, DTMs | Independent and non-commercial. For finding data, not as a source of record |
| e-Terra parcels / buildings (public view) | INSPIRE CP/BU view services (when up) | view only | Not a legal extract. Official data comes through OCPI |
| Agricultural parcels LPIS | APIA INSPIRE WMS (`inspire.apia.org.ro`, LPIS reference 2024) | **EPSG:3844** | View service |
| Hydrography, basins | ANAR INSPIRE (`portal-gis.rowater.ro`) | WMS | Some datasets **forbid commercial reuse without written consent** |
| Environment (Natura, habitats) | MMAP INSPIRE (`inspire.mmap.ro`) | WMS | Per dataset |
| GNSS RINEX | ROMPOS (paid credits) | RINEX | See ro-gnss-rompos |
| Satellite imagery | Copernicus Sentinel-1/2 (Data Space, Earth Engine) | UTM 34N/35N | Free, attribution |
| National-scale DEM fallback | Copernicus DEM GLO-30, EU-DEM | EGM2008 / EVRF heights | **Not MN75.** Convert or label the vertical datum |
| Streets, buildings fallback | OpenStreetMap (Geofabrik Romania extract) | WGS84 | ODbL, share-alike on derived databases |

## Rules

- **Write down the licence and attribution text** for every dataset in the
  project's data register *before* using it. Take the licence from the
  data.gov.ro page of the *edition you downloaded*: it changed between editions.
  For OGL-ROU-1.0 the display message is "Conține informații publice în baza
  Licenței pentru Guvernare Deschisă v1.0"; for CC BY 4.0 name the publisher,
  the dataset and the licence.
- **Write down the CRS and vertical datum per dataset.** INSPIRE services often
  serve ETRS89 (4258) or ETRS89-LAEA; national products use EPSG:3844 and
  MN75. Reproject display layers freely. Survey-grade data goes through ROMGEO
  (ro-coordinates-datums).
- Global DEMs (Copernicus, EU-DEM, SRTM) aren't in Black Sea 1975. A
  local offset is expected; never mix them with MN75 survey heights without
  stating it.
- Keep a **local copy and a checksum** of every download. ANCPI services
  disappeared for months in 2026.
- WMS views are for **viewing, not measuring**. Measure only on downloaded
  rasters/vectors with known resolution and accuracy.
- Never scrape personal data (owners) from public viewers.

## Workflow: "get base data for UAT X"

1. Resolve the UAT → SIRUTA code (INS list) → official limit polygon with
   [`scripts/uat_lookup.py`](scripts/uat_lookup.py) (below).
2. Check what's available for that area: LAKI coverage? Orthophoto year?
   APIA LPIS? Write down the dates.
3. Download, checksum and register (source, date, licence, CRS, vertical datum, resolution).
4. Clip to the UAT plus a buffer in EPSG:3844. Check alignment on a few
   well-defined features.
5. Hand over to processing (GeoAI skills / QGIS MCP).

## Script: `uat_lookup.py`

Needs `pyshp shapely pyproj`. Without local files it finds the newest INS and
ANCPI editions through the data.gov.ro API and caches them (`--cache`).

```bash
python scripts/uat_lookup.py siruta "Florești" --judet CJ           # code, type, parent UAT
python scripts/uat_lookup.py boundary "Florești" --judet CJ --buffer 500 \
    --out floresti_3844.geojson --register data-register.csv
python scripts/uat_lookup.py boundary --code <SIRUTA> --siruta-csv siruta.csv \
    --uat-file unitate_administrativa_uat.zip --offline                # outage / no network
```

- A village or component locality is climbed to its UAT through `SIRSUP`.
  Same name in several counties → exit 2 with the candidates. Ask for the
  county, don't guess.
- Output is EPSG:3844 GeoJSON. A layer in another CRS is reprojected with PROJ
  (metre level, fine for clipping, not for survey work).
- ANCPI's own `.prj` says `Romania_double_stereo` on `GCS_Pulkovo_1942`. The data
  are Stereo 70. The script recognises Stereo 70 by its projection parameters and
  leaves the coordinates as they are. Read literally, PROJ would shift them ~4.7 m.
  Do the same check by hand with any other tool (QGIS, ogr2ogr): assign EPSG:3844,
  don't reproject.
- Each run appends one register row per input file (source URL, edition,
  retrieval time, licence, attribution, CRS, SHA-256). Same file twice → no new row.
- Use SIRUTA and UAT editions from the same period. A UAT created after the
  UAT layer's date has no polygon (exit 2).

## Execution contract

- **Deliverables:** a data register table (source, URL, date, licence,
  attribution, CRS, vertical datum, resolution/accuracy, checksum) + data.
- **Stop** when a licence forbids the intended (commercial) use, or the
  source's CRS/vertical datum can't be determined.
- **References:** [authoritative sources](references/authoritative-sources.md)
