---
name: ro-gnss-rompos
description: GNSS surveying in Romania with ROMPOS (CNC/ANCPI CORS network). Use for RTK/NTRIP setup (caster rtk.rompos.ro, ports 2101/2105, mountpoints like RO_VRS_MSM5, i-MAX_MSM5, Nearest_4G), choosing network vs single-station corrections, RINEX ordering and post-processing, PPP results (PRIDE PPP-AR, CSRS, IGS/ITRF) that must become ETRS89-ROU [ETRF2000], field QA (fix status, redundancy, control points), and accuracy reporting for cadastre/topography. Converting the final ETRS89 coordinates to Stereo 70 + MN75 is handed to ro-coordinates-datums.
license: Apache-2.0
metadata:
  author: Patrick-Andrei Lefter
  version: "0.1.0"
  last-reviewed: "2026-12-05"
---

# GNSS & ROMPOS

Purpose: GNSS coordinates that are **in the right frame, at the right epoch,
with honest accuracy numbers**, ready for transformation. The recurring
failures: **PPP/ITRF results treated as ETRS89** (about 1 m error in 2026),
**float or single-epoch RTK fixes accepted**, and **controller grids that
differ from the office tool**.

## ROMPOS facts (*volatile*: re-check rompos.ro)

- Operated by CNC (Centrul Național de Cartografie) under ANCPI. Results are
  in **ETRS89** (Romanian realization ETRS89-ROU [ETRF2000]). Station
  coordinates are published in app.rompos.ro (RINEX info).
- Access: ANCPI account → **app.rompos.ro** → define the rover → active
  subscription. Without an active subscription the NTRIP login fails.
- **Caster `rtk.rompos.ro`**
  - **Port 2101**: network and Nearest products. **The rover must send NMEA GGA.**

    | Mountpoint | Type | Format | GNSS |
    |---|---|---|---|
    | `RO_VRS_MSM5` | VRS | RTCM 3 MSM5 | GPS+GLO+GAL+BDS |
    | `i-MAX_MSM5` | i-MAX | RTCM 3 MSM5 | GPS+GLO+GAL+BDS |
    | `Nearest_4G` | nearest station | RTCM 3 MSM5 | GPS+GLO+GAL+BDS |
    | `RO_MAX_3.1`, `RO_iMAX_3.1`, `RO_VRS_3.1`, `RO_FKP_3.1`, `Nearest_3.1` | network / nearest | RTCM 3.1 | GPS+GLO |
    | `*_2.3`, `VRS_CMR+`, `Nearest_CMR+` | legacy receivers | RTCM 2.3 / CMR+ | GPS+GLO |

  - **Port 2105**: single stations, no position needed. `CODE_3.1`
    (GPS+GLO) and `CODE_4G_MSM5` (+GAL+BDS). At BUCR, BUFT and SNIC the MSM5
    stream is replaced by `CODE_3G_MSM4`. Stations in Bulgaria, Hungary,
    Moldova and Ukraine are also on 2105, with a country-code prefix
    (e.g. `HU_MDEB_3.1`).
  - Mountpoints with **Test** in the name are not for production.
- Claimed real-time accuracy: ±2–3 cm horizontal (ROMPOS). A FIG 2023 study
  found ±5–7 cm for heights. **Budget heights separately.**
- RINEX for post-processing is paid via ROMPOS credits (app.rompos.ro).

## Choosing corrections

| Situation | Use |
|---|---|
| Modern multi-GNSS rover, good mobile data | `RO_VRS_MSM5` or `i-MAX_MSM5` |
| Rover can't send GGA | Port 2105 single station (choose the nearest, check baseline length) |
| Old receiver | RTCM 3.1 or 2.3 products |
| Near borders | Consider a neighbouring station on 2105, but stay in ETRS89 |

## Field QA (cadastre/topography)

- **Fixed solutions only.** Reject float. Log number of satellites, PDOP and
  the receiver's precision estimate per point.
- **Redundancy:** observe each important point (parcel corners on boundaries,
  control) **twice in independent sessions** (re-initialization, different
  satellite geometry; separate them in time). Compare the two sessions and
  record the differences.
- **Control:** occupy at least one point with known official coordinates
  (geodetic mark, ROMPOS station sheet) each day. Report residuals in E, N
  and H.
- Antenna height and reference point (ARP vs phase centre), measured and
  recorded. Most bad heights come from here.
- Multipath sites (walls, fences, trees, typical for parcel corners): use
  offset methods or a total station tied to GNSS control.

## Post-processing and PPP → ETRS89 (critical)

1. **Baseline/network processing** with ROMPOS RINEX: fix the station
   coordinates **in ETRS89 (ETRF2000) from app.rompos.ro**. Results are ETRS89.
2. **PPP** (PRIDE PPP-AR, CSRS-PPP, other IGS-based tools): results are in
   **ITRF/IGS20 at the observation epoch**. Convert to ETRF2000 *before* any
   Romanian transformation with `scripts/ppp_to_etrf2000.py` (EUREF 14-parameter
   Helmert via PROJ; ITRF2020/IGS20, ITRF2014/IGS14, ITRF2008/IGS08):
   ```bash
   python scripts/ppp_to_etrf2000.py --selftest
   python scripts/ppp_to_etrf2000.py --frame ITRF2020 --epoch 2026-11-14 \
       --in ppp.csv --out etrf2000.csv --lat lat --lon lon --h h   # or --xyz X Y Z, --epoch-col
   ```
   The epoch is mandatory (decimal year or ISO date). Output: `lat_etrf2000`,
   `lon_etrf2000`, `h_etrf2000`, the applied shift `dN_m dE_m dh_m`, and a
   provenance header (frame, EPSG codes, epoch, PROJ pipeline). The shift
   checked in București at epoch 2026.9 was **≈ 0.60 m (north–south) and
   ≈ 0.88 m (east–west), ≈ 1.06 m total**, and it grows by ≈ 2.5 cm/year.
   The result is ETRF2000 at the observation epoch; intraplate motion inside
   ETRF2000 (mm/yr) is not modelled, so tie cm-critical work to ROMPOS stations.
3. Then hand ETRS89 (lat, lon, h_ell) to **ro-coordinates-datums** → Stereo 70 + MN75,
   or do both steps at once: add `--st70 --grid rom_grid3d_25.09.spg` (calls
   `ro_transform.py` from ro-coordinates-datums, ROMGEO grid; adds `N_X E_Y H_MN75`).

## Controller vs office transformation

Field controllers ship their own Romanian grids (e.g. `Stereo70_ERTS89A`
datum grid, `EGG97_QGRJ_2023` / MN75 geoid files on Emlid). These are not
necessarily the ROMGEO 25.09 grid. Policy:
- **Store raw ETRS89** (lat, lon, h_ell) for every point, always.
- Produce the final Stereo 70 + MN75 in the office with ROMGEO.
- If controller Stereo 70 coordinates are used for stake-out, compare them
  with ROMGEO on the control points and report the offset.

## Reporting template

```
Frame: ETRS89-ROU [ETRF2000] (source: ROMPOS RTK, mountpoint RO_VRS_MSM5) | epoch: n/a (ETRF2000)
Points: 124 (118 fixed twice, 6 single, flagged) | control: 2 marks, residuals dE/dN/dH (cm): ...
Session differences: RMS E/N 1.2/1.4 cm, H 2.8 cm, max 4.1 cm (pt 57)
Transformation: ROMGEO grid 25.09 → Stereo 70 (EPSG:3844) + MN75 (EPSG:5781)
```

## Anti-patterns

- Feeding PPP output straight into ROMGEO (≈ 1 m error in 2026).
- Using the controller's Stereo 70 coordinates as the deliverable without
  documenting the grid.
- One RTK shot per boundary point, no control point, no session comparison.
- Mixing ellipsoidal and MN75 heights in one table.

## Execution contract

- **Deliverables:** raw ETRS89 table (for PPP: the `ppp_to_etrf2000.py` output with its header), QA table (fix, sats, PDOP, precision,
  session differences), control residuals, transformation provenance.
- **Stop** when the frame or epoch of GNSS coordinates is unknown.
- **References:** [authoritative sources](references/authoritative-sources.md)
