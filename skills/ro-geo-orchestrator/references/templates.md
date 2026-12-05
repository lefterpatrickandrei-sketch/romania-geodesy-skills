# Templates: register, provenance, stage log

## Data register (`register.csv`)

Semicolon-separated, UTF-8, one row per external dataset.

```
id;name;source_url;retrieved;licence;crs;vertical_datum;format;sha256;notes
d1;UAT limits;https://data.gov.ro/dataset/unitati-administrativ-teritoriale;2026-12-05;OGL-ROU-1.0;EPSG:3844;n/a;SHP;<hash>;
d2;LAKI II MNT tile;geoportal.ancpi.ro;2026-12-05;LAKI II MNT (attribution);EPSG:3844;EPSG:5781;ASCII grid;<hash>;attribution text copied
```

Rules: `retrieved` is the date the file was downloaded, not the dataset date
(put that in `notes`). Unknown values are written `unknown`, never left blank.
A WMS/WMTS used only for viewing is still registered, with `format=WMS`.

## Provenance record (one per artifact)

```json
{
  "artifact": "st70_mn75.csv",
  "sha256": "<hash>",
  "stage": 3,
  "produced_by": {"tool": "ro_transform.py", "version": "<git sha>",
                  "library": "romgeo 0.1.5", "grid": "ROMGEO 25.09",
                  "agent": "<agent/session>", "model": "<model id or none>"},
  "inputs": [{"file": "etrs89_points.csv", "sha256": "<hash>",
              "frame": "ETRS89-ROU [ETRF2000]", "epoch": "n/a (RTK)"}],
  "crs": "EPSG:3844", "vertical": "EPSG:5781",
  "check": {"name": "control mark residual", "result": "dN 0.012, dE -0.008 m",
            "passed": true},
  "created": "2026-12-05T10:00:00+02:00"
}
```

No personal data in provenance: refer to parcels by cadastral ID only if the
deliverable already contains it, never by owner.

## Stage log (in the final report)

```
| # | Stage | Skill | Artifact | Check | Result |
|---|---|---|---|---|---|
| 1 | Inventory | ro-geodata-sources | register.csv | licences + CRS listed | pass |
| 3 | Transform | ro-coordinates-datums | st70_mn75.csv | selftest + control | pass, 1.4 cm |
```

Then: open questions for the authorized person, invariants that could not be
satisfied (with reason), and the provenance records.

## Stop message (when an invariant can't be satisfied)

```
STOP at stage <n>: invariant <k> (<name>) not satisfied.
Found: <what>. Needed: <what>. Options: <a>, <b>. Decision owner: <role>.
```
