# Romania Geodesy Skills

[![ci](https://github.com/lefterpatrickandrei-sketch/romania-geodesy-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/lefterpatrickandrei-sketch/romania-geodesy-skills/actions/workflows/ci.yml)
![license](https://img.shields.io/badge/license-Apache--2.0-blue)
![skills](https://img.shields.io/badge/agent%20skills-6-green)

**Agent Skills that make AI coding agents do geodesy in Romania correctly:**
Stereo 70, ETRS89, Black Sea 1975 heights, the official ROMGEO transformation,
ROMPOS GNSS, ANCPI cadastre files and Romanian open data.

They work with any agent that reads the open [Agent Skills](https://agentskills.io)
format (`SKILL.md`): Claude Code, Claude apps, Codex, Gemini/Antigravity,
GitHub Copilot and others.

> Generic GIS skills know that CRS matters. These skills know that in Romania
> the default PROJ/QGIS transformation to Stereo 70 is **0.1–0.8 m off** the
> official grid, that GNSS heights are **32–43 m** above Black Sea 1975 heights,
> and that a CGXML file can store **X as Easting**.

## Explainer

**Live page:** [https://lefterpatrickandrei-sketch.github.io/romania-geodesy-skills/](https://lefterpatrickandrei-sketch.github.io/romania-geodesy-skills/) (interactive wrong/correct paths, glossary, video).

A 4-stage explanation of the repository: [text](docs/explainer/explainer.md) (Simplified Technical English), [diagram](docs/explainer/diagram.svg), [interactive page](docs/explainer/explainer.html) and a [54-second video](docs/explainer/video/explainer.mp4).

![Wrong path vs correct path](docs/explainer/diagram.svg)

## Skills

| Skill | Scope | Ships with |
|---|---|---|
| [`ro-geo-orchestrator`](skills/ro-geo-orchestrator/SKILL.md) | Plans multi-stage Romanian jobs, routes stages, enforces 10 national invariants | Pipeline template |
| [`ro-coordinates-datums`](skills/ro-coordinates-datums/SKILL.md) | Stereo 70 (EPSG:3844), ETRS89-ROU [ETRF2000], MN75 (EPSG:5781), ROMGEO vs TransDatRO vs 7-parameter, axis order | `ro_transform.py` (ROMGEO wrapper, self-test, axis locator) |
| [`ro-gnss-rompos`](skills/ro-gnss-rompos/SKILL.md) | ROMPOS NTRIP mountpoints and ports, field QA, PPP/ITRF → ETRF2000 | `ppp_to_etrf2000.py` (ITRF/IGS at epoch → ETRF2000, optional chain to Stereo 70), reporting template |
| [`ro-cadastre-ancpi`](skills/ro-cadastre-ancpi/SKILL.md) | .cgxml / .cpxml / .cp, e-Terra, Ord. 600/2023, ODG 1/2020, GDPR-safe QA | `cgxml_inspect.py` (privacy-safe inspector) |
| [`ro-geodata-sources`](skills/ro-geodata-sources/SKILL.md) | ANCPI/INSPIRE, LAKI LiDAR, APIA LPIS, SIRUTA, Copernicus; licences; service status | Data-register rules, `uat_lookup.py` (SIRUTA → UAT limit in EPSG:3844) |
| [`ro-autocadastru`](skills/ro-autocadastru/SKILL.md) | Cadastral draft (PARCELE, CLADIRI, DRUMURI) from orthophoto + coded topo: three drafts (ortho, topo, combined), evidence hierarchy, gates G0–G4, no-harm rule, stop-and-ask | Gate criteria, threshold template with origins |

They complement generic geospatial skill packs (e.g. GeoAI Skills): those
provide the GIS methodology, these add the national rules.

## Verified numbers (ROMGEO grid 25.09)

| Check | Result |
|---|---|
| ETRS89 → Stereo 70 → ETRS89 roundtrip | ≈ 0.13 mm (max, 5 points) |
| PROJ default (EPSG:15994) vs ROMGEO, 7 places | 0.09 – 0.79 m horizontal |
| Height anomaly ζ = h − H_MN75 across Romania | 32.4 m (Iași) – 43.1 m (Timișoara) |
| ITRF2020 → ETRF2000, București, epoch 2026.9 | ≈ 1.06 m |
| CGXML inspector on a real export: computed vs declared area | 4905.57 m² vs 4906 m² |

The tests in [`tests/`](tests) and the behaviour checks in [`evals/`](evals/test-prompts.md) reproduce them.

## Install

**Windows**
```powershell
git clone https://github.com/lefterpatrickandrei-sketch/romania-geodesy-skills
cd romania-geodesy-skills
powershell -ExecutionPolicy Bypass -File .\install.ps1 -CreateVenv
```
**Linux / macOS**
```bash
git clone https://github.com/lefterpatrickandrei-sketch/romania-geodesy-skills && cd romania-geodesy-skills
./install.sh --venv
```
The installers link (not copy) each skill into the agents' skill folders
(`~/.claude/skills`, `~/.agents/skills`, `~/.codex/skills`,
`~/.gemini/antigravity/skills`). They download the official ROMGEO grid
outside the repository, set `ROMGEO_GRID` and run the self-test.

**Single agent / manual:** copy a folder from `skills/` into your agent's skills
directory. **Claude apps:** zip one skill folder and upload it as a skill.

## Run the tests locally

The ROMGEO transformation tests need the official grid, which this repository
does not redistribute. `scripts/fetch_grid.py` downloads it from CNC's own
repository into the same per-user folder the installers use, checks its SHA-256,
and `pytest` then finds it without any environment variable.

**Windows (PowerShell)**
```powershell
py -m pip install romgeo numba numpy pyproj shapely pyshp pyyaml pytest
py scripts\fetch_grid.py          # -> %LOCALAPPDATA%\romgeo\rom_grid3d_25.09.spg
py -m pytest -q -rs
```
**Linux / macOS**
```bash
python3 -m pip install romgeo numba numpy pyproj shapely pyshp pyyaml pytest
python3 scripts/fetch_grid.py      # -> ~/.local/share/romgeo/rom_grid3d_25.09.spg
python3 -m pytest -q -rs
```
If you used the installers' virtual environment, run the same commands with its
Python (`%LOCALAPPDATA%\romgeo\.venv\Scripts\python.exe` or
`~/.local/share/romgeo/.venv/bin/python`). All tests should pass; a
`SKIPPED ... ROMGEO grid missing` line means the grid or `romgeo` is not
installed. A grid in another folder works too: `--dir <folder>`, then set
`ROMGEO_GRID` to the path it prints. CI sets `ROMGEO_REQUIRE_GRID=1`, which turns
a missing grid into an error instead of a skip.

## Design principles

- **Sources over memory.** Every skill has `references/authoritative-sources.md`
  with check dates. Facts that change are marked *volatile*.
- **Numbers are measured, not asserted.** Accuracy claims come from runs that
  you can repeat (`--selftest`, `tests/`).
- **Privacy by default.** No real cadastral exchange files in the repo. The
  inspector never prints names or personal ID numbers (CNP).
- **The licensed professional decides.** Skills prepare, check and flag. They
  never "accept" a cadastral documentation.

## Status & maintenance

Version 0.1.0 (2026-12-05). Re-checked items: EPSG registry, rompos.ro, the
`cartografie-ro` GitHub repositories, ANCPI regulations, and the status of
ANCPI's online services after the July 2026 cyber attack.
See [CHANGELOG](CHANGELOG.md).

## Licence

Apache-2.0 (see [LICENSE](LICENSE), [NOTICE](NOTICE)). This repository does not
redistribute ROMGEO code or grids. See [THIRD_PARTY.md](THIRD_PARTY.md).
Not affiliated with ANCPI, CNC or ROMPOS.

## Author

**Patrick-Andrei Lefter**: geodetic engineer, Romania. GNSS/ROMPOS, cadastre, photogrammetry, LiDAR, Python/PyQGIS, Google Earth Engine.
GitHub: [@lefterpatrickandrei-sketch](https://github.com/lefterpatrickandrei-sketch)

## Citation

See [CITATION.cff](CITATION.cff).
