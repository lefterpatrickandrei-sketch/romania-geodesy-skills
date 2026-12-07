# Drafts D1, D2, D3 and the source guards

In this skill "D1/D2/D3" are **drafts**. If the project also numbers its
decisions D1, D2…, write "draft D1" or "decision D1", never bare "D1".

## The three drafts

| Draft | Inputs | What it is good at | Typical weakness |
|---|---|---|---|
| **D1** | orthophoto only | everything visible: roofs, continuous walls and fences, street fronts, area without survey | roofs are larger than footprints; hidden fences; ghost buildings |
| **D2** | topo points + codes only | measured fences, corners, building sides, exact positions | gaps where nothing was measured; partial buildings |
| **D3** | D1 + D2 + rules + pattern zone | fills the gaps of each with the other | can break what D1 or D2 had right (no-harm rule) |

Improve each draft **in place** (history in git). Do not create new variants
(1F, 2E…) for every attempt.

## The no-harm rule

D3 ≥ best of (D1, D2) on **every** measure of the fixed list in
[gates-and-metrics.md](gates-and-metrics.md). A new source fills gaps; it does
not replace what was already right. Every element of D1 or D2 that is missing
in D3 has a written reason (replaced by …, rule …, flag).

A zone part with no topo (for example an island outside the survey) gives
**D3 = D1** there. Label it as ortho-only in the report.

## Guards

- D1 code may not open topo files. D2 code may not open orthophoto files.
- Implement the guard at file-open time, from the config (paths and roles),
  and test it: a D1 run pointed at a topo file must fail with an error.
- Scoring and reference layers are never opened by pipeline code. Only the
  validator's scripts read them.

## Order of work

1. Inventory and codes (stages 1–2). No geometry yet.
2. Test first: every new idea runs a few-minute test on real data, and the
   result is written down before the full build.
3. D1 and D2 are independent and can be built in either order. D3 starts only
   after G1 and G2 have a verdict.
4. Visual check on images at every gate, not only numbers.

## What the report must say about each draft

- inputs (files, checksums, CRS, resolution), model and weights if any, with
  licence of code, model and training data;
- every threshold used, with origin;
- counts: parcels, buildings by category, deduced vs measured boundary length;
- flags by type;
- what was **not** run (second zone, regression cases, independent validation).
