---
name: ro-autocadastru
description: Draw a Romanian cadastral draft (autocadastrare, cadastru sistematic, vectorizare parcele/clădiri/drumuri) from orthophoto and coded topo survey points, the way a cadastral surveyor would. Use when asked to produce or improve PARCELE, CLADIRI (casă principală CC vs anexă) and DRUMURI layers for a study zone, to compare ortho-only, topo-only and combined drafts, to check a draft against measured points, or to decide how fences, property corners, building corners and street fronts become boundaries. Enforces three drafts, an evidence hierarchy, gates with thresholds of known origin, and the no-harm rule. Coordinates go to ro-coordinates-datums, cadastre files and reception rules to ro-cadastre-ancpi.
license: Apache-2.0
metadata:
  author: Patrick-Andrei Lefter
  version: "0.1.0"
  last-reviewed: "2026-12-07"
---

# Romanian cadastral draft from orthophoto + topo (autocadastru)

Purpose: give the agent the **road**, not only the rules. A cadastral draft is
built in a fixed order, each stage ends in a **gate** with numbers, and the
agent **stops** where a human must decide. The geodesist (persoana autorizată)
checks and signs. The agent prepares, measures and flags.

The recurring failures this skill prevents: going straight to a combined
draft so nothing can be compared, grouping point codes by hand, inventing a
threshold "for now", letting an inferred line cut a house, guessing a street
front, and the builder grading its own work.

## Step 0: load the project's rules first

1. Look for the project's own rule files (for example `RULES.md`,
   `DECISIONS.md`, `STATUS.md`, a zone config such as `config/zone/<zone>.yaml`
   and a code sheet). Read them **before** any data.
2. Project rules and decisions win over this skill. This skill fills gaps.
3. List the project's **open questions**. Anything below that depends on one
   is a stop, not a default.
4. No project rules found: say so, use the defaults here, and write every
   choice into the threshold file with `origin: assumed`.

## The road (do not skip or reorder)

| # | Stage | Output | Gate |
|---|---|---|---|
| 1 | Inventory: CRS, native ortho resolution (cm/px), survey files, codes found vs code sheet | inventory report | all inputs in EPSG:3844, resolution stated |
| 2 | Codes → roles from the code sheet. Unknown or unconfirmed code = flag, no role | code table with counts | 0 codes grouped by hand |
| 3 | Merge repeated survey points with the **decided** parameters | merged points + originals in attributes | no parameter undecided |
| 4 | **Draft D1: orthophoto only** (topo blocked by a guard) | D1 layers | **G1** |
| 5 | **Draft D2: topo only** (ortho blocked by a guard) | D2 layers | **G2** |
| 6 | **Draft D3: combined**, by the evidence hierarchy | D3 layers + no-harm table | **G3** |
| 7 | Package: `DRUMURI`, `PARCELE`, `CLADIRI` + flag list | deliverable | **G4**, accepted by the human |

Details of each draft and the guards: [references/drafts-and-guards.md](references/drafts-and-guards.md).
Gate criteria and how to report them: [references/gates-and-metrics.md](references/gates-and-metrics.md).

**Why three drafts.** D3 must be at least as good as the **best of D1 and D2
on every measure** (the no-harm rule). Without D1 and D2 that claim can't be
checked, so a combined-only draft is not a finished D3.

## Evidence hierarchy (D3)

A weaker source never moves a boundary held by a stronger one. Every edge
keeps its provenance (`masurat`, `vazut`, `dedus`) and its level:

1. re-measured point or line (newer campaign wins)
2. measured topo line (fence, wall, party wall)
3. intersection of two measured fences
4. wall or fence continuously visible in the orthophoto
5. relevant permanent building (topo points or several sources)
6. inferred separation or closure, marked as inferred
7. flag: any conflict that can't be solved without inventing geometry

Rules that follow from it, plus buildings, fronts and roads:
[references/evidence-hierarchy.md](references/evidence-hierarchy.md).

## Hard rules

- Layers: only `DRUMURI`, `PARCELE` (the whole property; land-use categories
  as attributes), `CLADIRI` (main house CC vs annex as an attribute). Evidence
  layers stay in a separate debug file, not in the deliverable.
- Stereo 70 (EPSG:3844), metres. Never store or analyse in WGS84.
- Never invent, interpolate or move a measured point. The only exception is
  the mean of two determinations of the same point, if the project allows it.
- An **inferred line never cuts a relevant building**. If it can't fit, it
  stops and gets a flag. A flag on a cut is not a fix.
- Street front on the **physical limit** (wall or fence), never on the
  sidewalk. No measured or visible limit: flag, not a guessed offset.
- Do not guess legal status (public vs private). Separate physically:
  street, alley, passage → `DRUMURI`.
- Boundaries are straight lines between real corners. No steps to fit a number.
- No owner names or phone numbers in layers, logs or images.
- Use the reference product of another zone only as a **pattern** (shapes,
  topology), never as input, never for absolute sizes. Compute sizes per zone.

## Codes: load, don't guess

Point codes are **office-specific**. Load the project's code sheet and map
each code to a role (fence, fence end, limit without fence, property corner,
building, annex, building direction, road edge, road axis, height-only,
orientation mark). Unknown code → flag and count it. One shared loader for
every script. Roles and the patterns that use them:
[references/codes-and-patterns.md](references/codes-and-patterns.md).

## Thresholds: every number has an origin

Every threshold lives in a config file with `origin` (`rule`, `learned`,
`computed`, `assumed`) and `source`. No number in code. Assumed ones are
listed in the report. Template: [references/thresholds-template.yaml](references/thresholds-template.yaml).

## Stop and ask (never default these)

Stop, write the question with an **A/B image on the same case**, and wait for
the human when:

- a merge radius, code family or code meaning is undecided in the project;
- a front, a corner or a building split can only be decided by guessing;
- a gate fails twice on the same cause (go back to the plan, not a third patch);
- an invariant can't be met (CRS, provenance, privacy).

Write the open question in the project's single open-questions place.

## Roles

The builder does not grade its own draft. Gates are run by a **separate
session** (validator) with its own metrics script, and the human decides.
If you are the only session, say so in the report and mark the gate
`not independently validated`.

## Execution contract

- **Deliverables:** D1, D2, D3 layers (GeoJSON + DXF, EPSG:3844), the
  no-harm table, the gate report with numbers produced by a script, images
  for visual check, the flag list, the open questions, and the threshold file.
- **Dashboard:** one page that shows where the run is on the road, each gate
  (passed / failed / not evaluated), its numbers, images, flags and questions.
- **Stop** at every item in "Stop and ask" and when a gate fails.
- **References:** [drafts and guards](references/drafts-and-guards.md) ·
  [evidence hierarchy](references/evidence-hierarchy.md) ·
  [codes and patterns](references/codes-and-patterns.md) ·
  [gates and metrics](references/gates-and-metrics.md) ·
  [thresholds template](references/thresholds-template.yaml) ·
  [authoritative sources](references/authoritative-sources.md)
