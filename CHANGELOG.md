# Changelog

All notable changes are documented here. The project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]
### Added
- `ro-autocadastru`: the road for a cadastral draft from orthophoto + coded topo
  (three drafts with source guards, evidence hierarchy, code roles loaded from the
  project, drawing patterns, gates G0–G4 with the no-harm table, stop-and-ask list,
  threshold template with origins, dashboard contents). Text only; scripts follow.
- `scripts/fetch_grid.py`: downloads the official ROMGEO grid 25.09 to the per-user
  folder (Windows `%LOCALAPPDATA%\romgeo`, Linux/macOS `~/.local/share/romgeo`) and
  checks its SHA-256. Standard library only.
- `tests/conftest.py`: finds the grid in that folder, so the ROMGEO tests run locally
  without `ROMGEO_GRID`. `ROMGEO_REQUIRE_GRID=1` turns a missing grid into an error.
- `ro-gnss-rompos/scripts/ppp_to_etrf2000.py`: PPP/IGS results (ITRF2020/IGS20,
  ITRF2014/IGS14, ITRF2008/IGS08 at the observation epoch) → ETRS89-ROU [ETRF2000],
  CSV in/out (lat/lon/h or X/Y/Z, epoch as decimal year, ISO date or per-row column),
  shift columns, provenance header, `--selftest`, and `--st70` chaining into `ro_transform.py`.
- Tests: regression fixture, independent 14-parameter Helmert check (EUREF TN-1),
  CSV forms, epoch validation, ROMGEO end-to-end (with grid).
- First recorded run of the 10 behaviour evals (`evals/results/2026-12-05.md`).
- Eval 1 now uses a point not in the cheat sheet; skill selection check (`evals/trigger-check.md`).
- `uat_lookup.py` (ro-geodata-sources): locality name → SIRUTA code → UAT, official
  ANCPI UAT limit in EPSG:3844 (optional buffer), data-register rows with licence and checksum.
  Offline tests with synthetic SIRUTA and UAT layers.
### Changed
- `ro-geo-orchestrator` routes autocadastrare requests to `ro-autocadastru`.
- CI fetches the grid with `fetch_grid.py` (checksum verified) and fails instead of
  skipping when the grid is missing.
- ro-geodata-sources: SIRUTA (2022+) and ANCPI UAT (2020+) editions on data.gov.ro are CC BY 4.0, not OGL-ROU-1.0.

## [0.1.0] — 2026-12-05
### Added
- Skills: `ro-geo-orchestrator`, `ro-coordinates-datums`, `ro-gnss-rompos`,
  `ro-cadastre-ancpi`, `ro-geodata-sources`.
- `ro_transform.py`: ROMGEO wrapper with regression fixture (grid 25.09),
  roundtrip self-test, axis-order locator, PROJ 7-parameter comparison.
- `cgxml_inspect.py`: privacy-safe CGXML/.cp inspector with area and validity checks.
- Tests, CI workflow, installers for Windows and Linux/macOS, behaviour evals.
