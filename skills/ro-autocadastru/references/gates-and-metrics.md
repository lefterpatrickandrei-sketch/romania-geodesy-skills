# Gates and metrics

A gate is a list of criteria, each with a **threshold**, its **origin** and the
**direction** (↑ better, ↓ better, = exact). Rules for every gate:

- the numbers come from a scoring script, never from the builder's estimate;
- a different session (validator) runs it; the human decides;
- a gate is never relaxed to pass; only the human changes a threshold;
- visual check on images at every gate;
- a failed gate allows at most two fix rounds on the same cause, then back to
  the plan and the human.

Thresholds are project data. The values below are **kinds of criteria**; take
the numbers from the project's threshold file, or mark them `assumed`.

## G0: the instruments see the errors (before any new draft)

- Metrics reproduce known numbers on an old draft (if one exists).
- Each known error case (the human's annotated regression cases) has an
  automatic test that **fails on the old draft**. A test that passes on a known
  bad draft is useless.
- The hygiene check fails on a bait file (street name, coordinate, absolute
  path, forbidden import).

## G1: ortho-only draft

| Criterion | Direction |
|---|---|
| Buildings inflated vs mask consensus | ↓ (target 0) |
| Building vertices (median, P95) | ↓, within the pattern zone's range |
| Corners close to 90° | ↑ |
| Ghost buildings at known cases / missing buildings at known cases | 0 / 0 |
| Buildings lost vs previous D1 without a written reason | 0 |
| Buildings cut by inferred lines | 0 |
| Steps per parcel, oblique lines vs the block frame | ↓ |
| Front on sidewalk (area between line and visible wall) | ↓ |
| Overlaps / gaps / spikes | 0 / 0 / 0 |

## G2: topo-only draft

| Criterion | Direction |
|---|---|
| Fence points within 10 cm of a boundary (codes from the loader) | ↑, ≥ baseline |
| Hidden points: hold out groups of fence points, rebuild, measure distance (paired vs baseline, with 95% interval; overlap → "inconclusive") | ↑ |
| Random control and network length reported next to the number | yes |
| Measured chains lost | 0 |
| Wrong merges (same book above the duplicate radius; fence with building; height or orientation points in merges or outlines) | 0 |
| Parcels with two house numbers | ↓ |
| Parcels crossing a street | 0 |
| Rectangles closed from partial buildings | 0 |
| Oblique interior lines, steps | ↓ |

## G3: combined draft (no-harm)

Fixed no-harm list. D3 may not be weaker than the **best of D1 and D2 on each
row**:

| Measure | Direction | Usually best | Independent reference |
|---|---|---|---|
| Fence points ≤10 cm, ≤0.5 m, >2 m | ↑ ↑ ↓ | D2 | topo points |
| Hidden points ≤0.5 m, >2 m | ↑ ↓ | D2 | held-out points |
| Building points ≤10 cm | ↑ | D2 | topo points |
| Measured chains kept | = 100% | D2 | topo |
| Confirmed buildings kept | ↑ | D1 | mask consensus, not the D1 layer |
| Visible limits kept or with a written reason | = 100% | D1 | limit map |
| Buildings (of D1 **and** D2) cut by inferred lines | = 0 | both | source layers |
| Steps and oblique, on **unmeasured** edges only | ↓ | both | geometry |
| Unjustified parcels without a house; with 2+ houses; with 2+ house numbers | ↓ | both | buildings + house numbers |
| Overlaps, gaps, invalid | = 0 | both | geometry |

Plus: all automatic regression cases pass; measured building sides at 0.00 m
from merged points; ortho-only sides at the project offset; zone parts without
topo have D3 = D1; elements lost without a reason = 0.

## G4: the code does not know where it is

- Same zone, rotated and translated in memory, gives the same geometry (≤1 cm).
- Same command on another zone config runs without code changes.
- Hygiene on all code: 0 findings.
- The package (`DRUMURI`, `PARCELE`, `CLADIRI` + flag list) is accepted by the human.

## Honest scoring

- A reference product (another zone's final plan) is used only for scoring,
  never as input; the scoring code is not imported by the pipeline.
- A session that has read answer layers does not write pipeline code.
- Report a held-out zone or split; never only the zone the thresholds were tuned on.

## Dashboard

One HTML page per run, regenerated from the gate report (JSON):

- the road (stages 0–7) with the current position;
- each gate: passed / failed / not evaluated, criterion by criterion, number,
  threshold, origin;
- the no-harm table D1 / D2 / D3;
- images for visual check (overview + one per flag type);
- flags by type, open questions, assumed thresholds;
- provenance: inputs, checksums, model, session/role that produced each number.
