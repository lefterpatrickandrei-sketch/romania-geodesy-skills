# Changelog

All notable changes are documented here. The project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]
### Added
- First recorded run of the 10 behaviour evals (`evals/results/2026-12-05.md`).
- Eval 1 now uses a point not in the cheat sheet; skill selection check (`evals/trigger-check.md`).
- `uat_lookup.py` (ro-geodata-sources): locality name → SIRUTA code → UAT, official
  ANCPI UAT limit in EPSG:3844 (optional buffer), data-register rows with licence and checksum.
  Offline tests with synthetic SIRUTA and UAT layers.
### Changed
- ro-geodata-sources: SIRUTA (2022+) and ANCPI UAT (2020+) editions on data.gov.ro are CC BY 4.0, not OGL-ROU-1.0.

## [0.1.0] — 2026-12-05
### Added
- Skills: `ro-geo-orchestrator`, `ro-coordinates-datums`, `ro-gnss-rompos`,
  `ro-cadastre-ancpi`, `ro-geodata-sources`.
- `ro_transform.py`: ROMGEO wrapper with regression fixture (grid 25.09),
  roundtrip self-test, axis-order locator, PROJ 7-parameter comparison.
- `cgxml_inspect.py`: privacy-safe CGXML/.cp inspector with area and validity checks.
- Tests, CI workflow, installers for Windows and Linux/macOS, behaviour evals.
