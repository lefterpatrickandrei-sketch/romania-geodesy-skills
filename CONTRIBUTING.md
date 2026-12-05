# Contributing

Contributions from surveyors, GIS engineers and researchers are welcome.

## Rules for content

1. **Every fact needs a source.** Add it to the skill's
   `references/authoritative-sources.md` with the date you checked it. Mark
   facts that change (service URLs, mountpoints, grid versions, amendments) as *volatile*.
2. **Every number needs a reproduction.** Accuracy figures come from a test or
   script output, not from memory.
3. **No personal data.** Never add real CGXML/CPXML/CP files, owner names,
   CNP or addresses. Use synthetic fixtures (`tests/fixtures`).
4. **No redistributed third-party grids or code** (see THIRD_PARTY.md).
5. **Legal citations must be current.** Give the act and the article, and
   say "UNVERIFIED" when you can't.

## Workflow

1. Open an issue that describes the problem or the missing rule.
2. Branch, change, and run `pytest -q -rs`. Get the ROMGEO grid once with
   `python scripts/fetch_grid.py` (Windows: `py scripts\fetch_grid.py`); the
   tests find it in the default folder. See "Run the tests locally" in the README.
3. Update `CHANGELOG.md` and the `last-reviewed` date in the touched `SKILL.md`.
4. Open a pull request. Describe how you verified the change.

## Skill format

`skills/<name>/SKILL.md` with YAML frontmatter (`name` = folder name,
`description` ≤ 1024 characters, no angle brackets), optional `references/`,
`scripts/`, `tests/`. Keep `SKILL.md` under ~200 lines and put detail in
`references/`.

Be respectful: see the [Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).
