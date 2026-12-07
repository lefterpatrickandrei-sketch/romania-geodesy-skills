# Point codes, roles and drawing patterns

## Codes are office-specific

Every surveying office has its own code sheet. There is no national standard
for topo point codes. So:

1. Load the project's code sheet (YAML or CSV) through **one** loader that every
   script imports. Never write a set like `{"G", "LP"}` in a script.
2. Map each code to a **role** (below). The mapping is project data.
3. A code that is not on the sheet, or whose meaning is not confirmed by the
   project owner, gets **a flag and no role**. Report how many points have it.
4. Modifiers written next to a code (re-measured, direction, storeys…) are
   parsed as modifiers, not as new codes.
5. Never let a parser turn a code into a height (a line `id E N code` with no
   height must keep its code). Test this case.
6. Do not filter points by hard-coded coordinate ranges. Filter by the zone
   polygon from the config.

## Roles

| Role | Forms boundaries? | Joins in point merging? | Notes |
|---|---|---|---|
| `fence` | yes | with fence family | measured fence point |
| `fence_end` | yes | with fence family | the fence stops here |
| `limit_no_fence` | yes | with fence family | property limit without a fence |
| `property_corner` | yes | with fence family | corner of the property |
| `gate` | yes | with fence family | project decides |
| `building` | building outline | with building family | main house or generic building |
| `annex` | building outline | with building family | annex |
| `building_direction` | no | no | direction hint, not a corner |
| `road_edge` | road limit | with road family | |
| `road_axis` | no | no | used for street direction only |
| `height` | **never** | **never** | height-only points |
| `orientation` | **never** | **never** | marks a side or a corner; never a measured detail |
| `other` | no | no | utilities, trees, poles… |

Families for merging are a **project decision**. If the project has not decided
them, merging across codes is a stop, not a default.

## Point merging (same point measured twice)

The project sets: the radius for numeric duplicates in the same field book, the
radius for the same detail in different books, what happens to a re-measured
point, and what happens to groups of 3+ points within the radius. The safe
procedure, once those are decided:

- same field book: merge only numeric duplicates within the small radius;
- different books: same family, mutual nearest neighbours, no third candidate
  in the radius → mean of the two; keep both originals and their distance in
  attributes; height differences do not block a merge;
- re-measured point: take it alone, no mean;
- groups of 3+: flag (unless the project decided otherwise).

If any of these is undecided: stop. Do not use a "provisional" radius.

## Orientation marks

An office may place a non-measured point to help the draughtsman. Two common
uses (the project's zone config says which one applies):

- **Building corner hint.** Two measured building corners with an orientation
  mark next to the gap: do not join them with a diagonal; add the right-angle
  corner on the side of the mark, marked inferred. The mark stays outside the
  building.
- **Free side of a parcel.** A fence that stops at a property corner, with an
  orientation mark beyond it: do not extend the fence through the mark's area;
  the parcel beyond stays whole. Unclear → flag.

Elsewhere the same code may be a plain height. Never guess the use from one
zone and apply it to another.

## Drawing patterns (wrong → right)

Write each pattern as: when it applies, when it does not, steps, the wrong
result. Keep an image per pattern (wrong on the left, right on the right).

| Pattern | Right result |
|---|---|
| Corner hint at a building | right-angle corner on the hint's side, inferred, hint outside |
| Fence stops at a property corner, free area beyond | fence not extended, far parcel whole |
| Partly fenced property | limit through all property corners; fence stops at its end point; limit continues without fence; no inferred line across the property |
| Whole property with house and garden | one parcel; categories as attributes; no unmeasured line between them |
| Property corner and fence end at the same place, different books | one vertex (mean), if within the project's radius |
| Retracted fence | limit on the property corners; "retracted fence" attribute; at the street front the limit goes on the fence |
| Shared boundary | one line, same vertices, no sliver, no overlap |

## Writing patterns and rules

Short steps in the imperative, one idea per sentence, one word one meaning
(a small glossary). This keeps facts intact when an agent reads them.
