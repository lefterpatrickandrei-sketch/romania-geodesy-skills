# Evidence hierarchy and the rules that follow from it

A weaker source never moves a boundary held by a stronger source. Each edge
stores `provenienta` (`masurat` / `vazut` / `dedus`), its level (1–7) and the
id of its source.

| Level | Evidence |
|---|---|
| 1 | Re-measured point or line from a newer campaign. A point marked as re-measured replaces the old one, without averaging. |
| 2 | Measured topo line: fence, wall, party wall. |
| 3 | Intersection of two measured fences. |
| 4 | Wall or fence continuously visible in the orthophoto. |
| 5 | Relevant permanent building (topo points, or confirmed by several sources). |
| 6 | Inferred separation or closure, marked as inferred. |
| 7 | Flag: a conflict that can't be solved without inventing geometry. |

## Boundaries

- **Inferred line vs building.** An inferred line never cuts the body of a
  relevant building. If it doesn't fit, it stops and gets a flag. Place
  buildings as constraints **before** choosing lines, not as a correction after.
- **Measured line vs roof.** A measured line stays. The roof is retracted or
  split on the party wall.
- **Measured line over a roof (one or two buildings?).** The image alone can't
  tell. Decide from ground evidence: (A) evidence of two buildings (building
  codes on both sides, two house numbers) → two buildings sharing the line;
  (B) one house whose eave hangs over the measured fence → one building
  stopped at the fence; unclear → flag.
- **Straight lines.** Boundaries are unified into straight lines between real
  corners. No steps or detours to fit an area.
- **Shared boundary.** Two neighbouring properties share one line with the same
  vertices: no slivers, no overlaps.
- **Measured chains are never dropped.** A measured fence segment present in D2
  must be present in D3, or carry a written reason.

## Street fronts and roads

- The front goes on the **wall or fence** (physical limit), never on the
  sidewalk.
- If a property corner is measured in front of a retracted fence, the front
  still goes on the fence; record the corner and the retracted fence as attributes.
- No measured and no visible front: **flag**. Do not place it at an average
  distance from the street axis.
- A corridor becomes `DRUMURI` only if it is a through passage or an alley that
  serves a parcel with no other access.
- Do not decide public vs private. Separate physically and functionally only.

## Buildings

- Draw the **footprint at ground level**. Sides measured by topo stay exactly on
  the points. Sides taken only from the roof get an inward offset set by the
  project (with its origin); never a large fixed "eave" retraction.
- Two buildings joined by a party wall, seen only in the orthophoto: the shared
  wall is one line, without offset; the offset applies to outer sides only.
- A partially measured building keeps its full ortho shape with the measured
  sides snapped to topo. In the topo-only draft (no ortho), keep the measured
  sides as lines with a flag; do not close an invented rectangle.
- Physically distinct objects stay distinct (main house ≠ annex attached to it).
- Category (CC vs annex) comes from topo codes when present. Otherwise it is
  inferred and **marked inferred**; do not take it from a neighbour's points.
- Each building corner point belongs to one building only. A neighbour's point
  does not confirm a ghost roof.
- Shapes: right angles where the building is rectangular, few vertices; no
  inflation beyond the evidence.

## Parcels

- `PARCELE` = the whole property. Land-use categories are attributes; do not
  draw unmeasured lines between them.
- A partly fenced property closes through all its property-corner points; the
  fence stops at its fence-end point and the limit continues as a limit
  without fence.
- Usually one main house per parcel. A parcel with 0 or 2+ main houses, or two
  house numbers, is reported (not forced).
- Absolute lot sizes come from the zone itself (measured distribution), never
  from another zone.
