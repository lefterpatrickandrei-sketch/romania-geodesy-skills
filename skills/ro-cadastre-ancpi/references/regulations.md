# Regulations map (cadastre)

Status as of 2026-12-05. Re-check on legislatie.just.ro before citing in a
deliverable.

| Act | Scope | Key verified points |
|---|---|---|
| Legea 7/1996 | Cadastre and land book | Base law |
| Ord. DG ANCPI 600/2023 | Regulation for reception and registration in cadastre and land book (sporadic) | In force 14 Feb 2023; replaced Ord. 700/2014. Amended by Ord. 1255/2023, 421/2024, 293/2026 (in force 8 Mar 2026) and 1323/2026 (MO 623/29 Jul 2026). Area and accuracy rules: see the table below |
| Ord. DG ANCPI 700/2014 | **Repealed** (replaced by 600/2023) | Cite only historically |
| Regulament ODG 1/2020 (07.01.2020) | Systematic cadastre (PNCCF) | In force 28 Jan 2020 (MO 56bis); last amendment seen on legislatie.just.ro: Ord. 2425/2024 (in force 30 Dec 2024). Art. 2 defines `.cgxml`; Art. 20(2) `ID.cgxml` + `ID.pdf`; Art. 21 Stereo 1970; Art. 27(2) precision 1:2000 intravilan / 1:5000 extravilan; Art. 39/53 deliverables .tiff (georeferenced), .shp, .dxf, .pdf |
| Ord. 107/2010 | Authorization of natural/legal persons for cadastre, geodesy, cartography | Defines "persoană autorizată" |

## Verified area and accuracy rules

Checked on 2026-12-05 against the consolidated texts on legislatie.just.ro
(Reg. 600/2023: document 307663, form including Ord. 293/2026; Ord. 1323/2026
does not touch these articles. ODG 1/2020: document 222677).

### Reg. Ord. 600/2023 (sporadic)

| Rule | Value | Article |
|---|---|---|
| Contour point identification error | ±10 cm fenced (împrejmuit), ±30 cm unfenced | Art. 31(2)(a) |
| Relative position error of contour points | ±10 cm | Art. 31(2)(b) |
| Absolute position error (incl. support network) | ±20 cm fenced, ±40 cm unfenced | Art. 31(3) |
| These errors must not create overlaps; the common boundary is unique | — | Art. 31(4) |
| Parcel areas sum to the immovable area; parcel/immovable areas rounded to m²; building areas to 0.1 m² | — | Art. 31(1)(d) |
| First registration, measured area **larger** than deed/CF area, intravilan | up to +15 % incl., with authentic declaration | Art. 73(1) |
| Same, extravilan (property-law zones, digital parcel plan received) | up to +5 % incl., with authentic declaration | Art. 73(2) |
| First registration, measured area **smaller** than deed | allowed, with owner's declaration on own responsibility | Art. 73(3) |
| Area increase of a registered immovable, intravilan | up to +15 % incl. | Art. 98(1) |
| Area increase, extravilan (with received parcel plan) | up to +5 % incl. | Art. 99(1) |
| Area change of immovables resulting from alipire/dezlipire | max 2 % vs CF | Art. 98(2) |
| Area change by repositioning (repoziționare) | up to ±2 % of the measured CF area, once only | Art. 104(3)-(4) |
| Coordinate rectification changing area by more than ±2 % | needs "actualizare informații tehnice" instead | Art. 109(4) |
| Building reception: linear position error | ±20 cm | Art. 37(1^3)(a) (since 8 Mar 2026) |
| Building reception: built area at ground (suprafață construită la sol) | up to ±2 % | Art. 37(1^3)(b) |
| Building reception: useful area (suprafață utilă) | up to ±3 % | Art. 37(1^3)(c) |
| Field check exceeding the building tolerances | request rejected | Art. 37(1^4) |

The 15 % / 5 % thresholds are **procedural** (which documents are needed to
register a larger area), not measurement tolerances. Above them a different
procedure applies; they are not an accept/reject rule for a survey.

### ODG 1/2020 (systematic)

No percentage or formula tolerance for areas. The registered area depends on
the case:

| Case | Rule | Article |
|---|---|---|
| Intravilan, fenced | measured area, whatever the deed says (neighbours or topo identifiers match the deeds) | Art. 28(4)(a) |
| Intravilan, unfenced | measured area if ≤ deed; if larger, ownership for the deed area and the surplus noted as possession | Art. 28(4)(c) |
| Mixed intra/extravilan | same split fenced/unfenced; surplus in ex-cooperative zones goes to the local land commission reserve | Art. 28(5) |
| Extravilan, under land laws (pre-1990 extravilan) | surplus over the deed stays with the local land commission | Art. 29(5)(a) |
| Extravilan, not under land laws | fenced: measured area; unfenced: measured if ≤ deed, else deed area | Art. 29(5)(b) |
| Positional precision | as for 1:2000 plans (intravilan) / 1:5000 (extravilan) | Art. 27(2) |

Article numbers above follow the consolidated form; check the paragraph
against the current text before quoting.

## Removed claims (not found in the official texts)

| Claim | Finding |
|---|---|
| Area tolerance `T = 0.0008·M·√S + 0.00005·S` | Not in Reg. 600/2023 nor ODG 1/2020 (consolidated). **Removed.** Never enforce or quote it as law |
| "≤ 10 cm tolerance, Ord. 700 / 1/2020 art. 31" | Wrong citation. ODG 1/2020 art. 31(1) is repealed and has no tolerance; Ord. 700/2014 is repealed. The ±10 cm value exists in **Reg. 600/2023 art. 31(2)** and is a **point** error, not an area tolerance |
| "Max ±2 % for fenced parcels" | No such rule. ±2 % exists only for alipire/dezlipire (art. 98(2)), repositioning (art. 104, 109(4)) and building built area (art. 37(1^3)(b)), all in Reg. 600/2023 |

Policy: use only the rules in the tables above, each with its article. Any
other number is a review hint, never an accept/reject rule.
