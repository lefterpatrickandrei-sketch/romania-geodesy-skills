# Changelog

All notable changes are documented here. The project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]
### Added
- `scripts/fetch_grid.py`: downloads the official ROMGEO grid 25.09 to the per-user
  folder (Windows `%LOCALAPPDATA%\romgeo`, Linux/macOS `~/.local/share/romgeo`) and
  checks its SHA-256. Standard library only.
- `tests/conftest.py`: finds the grid in that folder, so the ROMGEO tests run locally
  without `ROMGEO_GRID`. `ROMGEO_REQUIRE_GRID=1` turns a missing grid into an error.
### Changed
- CI fetches the grid with `fetch_grid.py` (checksum verified) and fails instead of
  skipping when the grid is missing.

## [0.1.0] — 2026-12-05
### Added
- Skills: `ro-geo-orchestrator`, `ro-coordinates-datums`, `ro-gnss-rompos`,
  `ro-cadastre-ancpi`, `ro-geodata-sources`.
- `ro_transform.py`: ROMGEO wrapper with regression fixture (grid 25.09),
  roundtrip self-test, axis-order locator, PROJ 7-parameter comparison.
- `cgxml_inspect.py`: privacy-safe CGXML/.cp inspector with area and validity checks.
- Tests, CI workflow, installers for Windows and Linux/macOS, behaviour evals.
