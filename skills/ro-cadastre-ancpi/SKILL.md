---
name: ro-cadastre-ancpi
description: Romanian cadastre and land-book (cadastru și carte funciară) work under ANCPI/OCPI rules. Use for reading, generating, checking or explaining .cgxml / .cpxml / .cp files, e-Terra exports (TERENURI_ACTIVE, CLADIRI_ACTIVE), systematic (sistematic, PNCCF) or sporadic (PAD, dezmembrare, alipire) documentation, parcel/building areas, use categories (CC, A, P, V…), building codes (C1, CL, CA), area mismatch (suprafață măsurată vs din act), DXF/SHP deliverables, reception rules (Ordinul 600/2023, Regulament ODG 1/2020), and GDPR-safe handling of owner data. Coordinates and transformations go to ro-coordinates-datums.
license: Apache-2.0
metadata:
  author: Patrick-Andrei Lefter
  version: "0.1.0"
  last-reviewed: "2026-12-05"
---

# Romanian Cadastre (ANCPI / e-Terra)

Purpose: turn survey data and ANCPI files into cadastral products that
**pass reception at OCPI**, while handling owner data lawfully. The recurring
failures: **citing a repealed regulation** (Ord. 700/2014), **inventing
tolerances**, **swapped X/Y in exchange files**, and **printing names/CNP**
from a CGXML.

## Legal frame (check currency before citing)

| Act | What it governs | Status (2026-12-05) |
|---|---|---|
| Legea 7/1996 (cadastru și publicitate imobiliară) | Basis of everything | In force, frequently amended |
| **Ordinul DG ANCPI 600/2023**: Regulament de recepție și înscriere | Sporadic works, reception, registration | In force since **14 Feb 2023**, **replaced Ord. 700/2014**; amended since (e.g. Ord. 1255/2023) |
| **Regulament ODG 1/2020**: lucrări sistematice de cadastru | Systematic registration (PNCCF) | In force since 28 Jan 2020; ANCPI consolidation of 17 Dec 2025 |
| Ord. 107/2010 | Authorization of surveyors (persoane autorizate) | In force, amended |

Rules:
- **Never cite Ord. 700/2014 as current.** Old code comments and notes do. Map
  each old reference to the article in 600/2023 or ODG 1/2020, or mark it UNVERIFIED.
- **Every numeric tolerance must carry its article.** If you can't name it,
  write `UNVERIFIED` and don't enforce it automatically. A formula from an
  AI-generated note isn't a source.
- Verified from ODG 1/2020 (consolidated): Art. 21 requires **Stereo 1970**.
  Art. 27(2) requires precision of a **1:2000 plan in intravilan and 1:5000 in
  extravilan**. Art. 20(2) says data is stored as **`ID.cgxml`** with documents
  as **`ID.pdf`**. Deliverables (Art. 39/53) are **.tiff georeferenced, .shp,
  .dxf, .pdf**.

## File types: identify before parsing

| You see | It is | How to tell |
|---|---|---|
| `.cgxml` | ANCPI XML for **systematic** registration (ODG 1/2020 Art. 2 definition) | Root `<CGXML>`, tables as repeated elements |
| `.cpxml` | ANCPI XML for **sporadic** documentation; same family as .cgxml | XML |
| `.cp` (zip) | The digital cadastral documentation package uploaded to e-Terra | Starts with `PK` |
| `.cp` (text) | **Not ANCPI**: TopoLT/office "inventar de coordonate" (`Nr, X, Y, Z, Cod`) | Plain text, header like `X_Nord,Y_Est` |
| e-Terra export DXF/SHP layers `TERENURI_ACTIVE`, `CLADIRI_ACTIVE` | Registered parcels/buildings from OCPI | Layer names |

Run `scripts/cgxml_inspect.py FILE` first. It detects the kind, counts
tables, rebuilds polygons and checks areas **without printing personal data**.

## CGXML structure (v3.0 export, verified on a real file)

Tables (each a repeated element under `<CGXML>`): `Address`, `Deed`,
`FileDescription`, `Land`, `Parcel`, `Person`, `Points`, `Registration`,
`RegistrationXEntity`. Building tables appear when buildings exist. The field
list is in [references/cgxml-structure.md](references/cgxml-structure.md).

Key relationships:
- `Land.LANDID` ← `Parcel.LANDID` (a land has 1..n parcels, each with its own `USECATEGORY`)
- `Points.IMMOVABLEID` = the `LANDID` (or building id) the vertex belongs to; order by `Points.NO`
- `Registration` ↔ `RegistrationXEntity` ↔ `Land`; `Deed` via `DEEDID`; `Person` via `REGISTRATIONID`
- `Land.MEASUREDAREA` (measured, m², rounded) vs `Land.PARCELLEGALAREA` (from deed)

**Axis order:** in the inspected file `<Points><X>` was the **Easting** and
`<Y>` the Northing, the opposite of Romanian "X = Nord". Confirm every file
with `cgxml_inspect.py --grid <ROMGEO grid>` and the UAT (`Address.SIRSUP`).

## Personal data (GDPR): hard rules

- `Person` holds names, `IDCODE` (= **CNP**), addresses. **Never** print,
  log, commit, embed in prompts or send to an external API. Report counts only.
- Test fixtures are **synthetic** (see `tests/fixtures/`). Never copy a real
  CGXML into a repo.
- Derived products (ML labels, previews, shared viewers) carry geometry and
  technical attributes only.

## Workflow: QA of a cadastral exchange file

1. `python scripts/cgxml_inspect.py file.cgxml --json qa.json --grid <grid>`
2. Resolve the axis order (UAT check). Convert to the GIS convention
   (x = Easting) **once**, at import, and document it.
3. For each immovable, check:
   - Ring closes, no duplicate vertices, valid polygon.
   - Computed area vs `MEASUREDAREA`. MEASUREDAREA is rounded to m², so the
     default tolerance is 1 m².
   - Sum of `Parcel.MEASUREDAREA` equals `Land.MEASUREDAREA`.
   - Measured vs legal area difference in %. Report it, and name the
     procedure it triggers from the verified table in
     [references/regulations.md](references/regulations.md) (e.g. Reg.
     600/2023 art. 73/98/99: +15 % intravilan, +5 % extravilan). These are
     procedural thresholds, not survey accept/reject tolerances.
4. Topology against neighbours: no overlaps or gaps against e-Terra
   `TERENURI_ACTIVE`. Shared boundaries snap to **shared vertices**.
5. Buildings lie inside their land. Building numbering is C1, C2… per land,
   with a legal destination code (e.g. CL locuință, CA anexă). Check the
   current e-Terra nomenclator for the full list.
6. Use categories (categorii de folosință): use the e-Terra nomenclator codes
   (common: A arabil, P pășune, F fâneață, V vie, L livadă, PD pădure,
   CC curți-construcții, DR drum, HR/HB ape, N neproductiv). Verify the
   nomenclator before validating codes.

## Workflow: from survey to deliverable

- Survey points: Stereo 70 + MN75 via ROMGEO (ro-coordinates-datums). Never
  use PROJ's 7-parameter shift.
- Polygons: build from coded points (gard, mejdie, poartă, clădire…). The
  point-code dictionary is **project/office specific**, so load it from the
  project (e.g. `codes.yaml`) instead of assuming a national standard.
- Export: DXF/SHP in EPSG:3844 with the layer and attribute names required by
  the receiving OCPI, plus `ID.cgxml` / `ID.pdf` for systematic work.
- The authorized person (persoana autorizată) decides and signs. The agent
  prepares and flags; it does not "accept" a documentation.

## Operational status (*volatile*)

After the **ransomware attack of 14 July 2026**, ANCPI systems went down.
e-Terra was restarted for OCPI staff and notaries on **11 Aug 2026** and for
authorized surveyors on **12 Aug 2026**. As of mid-November 2026, **Geoportal,
MyEterra and ePay were still reported offline**. Check status before planning
work that needs online ANCPI services, and keep local copies of every export
you receive.

## Anti-patterns

- Enforcing an area tolerance formula that has no article reference.
- Treating every `.cp` as the ANCPI package.
- Snapping parcels to e-Terra geometry by default. e-Terra is evidence, not
  ground truth. Conflicts are flagged for the surveyor.
- Using GIS `x` as Romanian `X`.
- Sharing a viewer or dataset that contains owner names.

## Execution contract

- **Deliverables:** QA report (per immovable: area check, topology, axis
  order, issues), corrected geometry, and the list of regulations cited with articles.
- **Stop** when the axis order, the regulation version or the receiving OCPI's
  format requirements are unknown.
- **References:** [CGXML structure](references/cgxml-structure.md) ·
  [regulations](references/regulations.md) ·
  [authoritative sources](references/authoritative-sources.md)
