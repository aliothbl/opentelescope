# Feature: cli

**Keywords:** roman, typer, search, download, info, preview, to-fits, exit code, warnings, logging, --debug, --verbose
**Main files:**
  - src/opentelescope/cli.py
  - pyproject.toml (`[project.scripts] roman = "opentelescope.cli:app"`)
  - tests/test_cli.py
**Summary:** The `opentelescope` command line (typer): `search`, `download`, `info`, `preview`, `to-fits` over the archive/io/viz APIs, with readable `error:`/`warning:`/`info:` messages, exit codes and no traceback unless `--debug`.

## Specs for this feature
### Completed
- SPEC-20261208-1848-roman-explorer-nucleo | 2026-12-09 | `12c2cef` | roman-explorer core
- SPEC-20261210-1711-mission-providers-mast | 2026-12-10 | `821c2fb` | `opentelescope missions` and `--mission` on search/download
- SPEC-20261210-1713-output-polish | 2026-12-10 | `1782431` | output polish: plurals, one line per download, matplotlib with_extremes
- SPEC-20261209-0845-release-pypi | 2026-12-10 | `3a321db` | `opentelescope search --since/--with-size`; pipx install test on three OS; PyPI release workflow
- SPEC-20261218-1652-rename-opentelescope | 2026-12-18 | `67fe34c` | command renamed from `roman` to `opentelescope`
### Planned (future/)
- SPEC-20261209-0845-roman-get-cli | `fetch`, `--json` and READMEs in three languages | phase 2

## Current state
Global options: `--version`, `-v/--verbose` (INFO progress), `--debug` (DEBUG + tracebacks). Commands:
- `search` — `--target`, `--ra/--dec/--radius`, `--program`, `--filter`, `--level L1|L2|L3`, `--limit`, `--refresh`, `-o FILE.ecsv` (folder created; existing file refused unless `--overwrite`, checked before querying MAST). At least one of target/coordinates/program/filter is required. Prints a short table and the row count.
- `download IDS... | --from TABLE.ecsv` — `--dest DIR`, `--level`; prints the downloaded paths on stdout; progress bar only on a TTY.
- `info FILE` — level, filter, detector, exposure time, center, shape, unit.
- `preview FILE -o OUT.png` — `--stretch`, `--pmin/--pmax`, `--cmap`, `--size`, `--axes/--no-axes` (axes figure at 150 dpi, or the bare reduced PNG); folder created in both modes.
- `to-fits FILE -o OUT.fits|DIR/` — `--overwrite` (a FITS input is refused: JWST/HST products are already FITS).
- `search --since DATE` (on or after, UTC; adds the `obs_date` column to the printed table) and `--with-size` (adds `size_bytes`; one extra MAST request per dataset) for every mission; an invalid date exits 2 (SPEC-20261209-0845-release-pypi).
- `missions` — table of missions with status (available: roman, jwst, hst; planned: tess, gaia, euclid, sdss, rubin) (SPEC-20261210-1711).
- `--mission roman|jwst|hst` on `search` (default roman, plus `--instrument`) and `download` (default: the table's mission, else roman); a planned mission exits 1 with `MissionNotAvailable`. `info`/`preview` open JWST/HST FITS. An HST search answered by the CAOM fallback prints `warning: ... the results come from the MAST Observations catalog instead`.

Distribution (SPEC-20261209-0845-release-pypi): `tests/test_install.py` builds the wheel/sdist (`uv build`), checks their contents (package, `py.typed`, entry point, metadata; sdist limited to src/tests/package docs by `[tool.hatch.build.targets.sdist] include`) and installs into a throwaway tool dir, then runs `opentelescope --help`, `--version`, `missions`; modes via `OPENTELESCOPE_INSTALL_TEST`: `uv-offline` (default suite, skips without the uv cache) or `pipx` (CI job `install` on ubuntu/macos/windows, Python 3.11; `uvx pipx` fallback). `.github/workflows/release.yml` on tag `v*`: tag/`__version__`/changelog check → tests → `uv build` → `twine check --strict` → TestPyPI → pipx install from TestPyPI on three OS → PyPI, Trusted Publishing only (environments `testpypi`/`pypi`, tags `v*` only). Release steps: README "Releasing".

Errors: `OpenTelescopeError`/`OSError` → `error: ...`, exit 1; `ValueError` → usage error, exit 2; typer usage errors exit 2; anything else → "unexpected error (...); run with --debug for details", exit 1. Output: our warnings (`OpenTelescopeWarning` subclasses, e.g. `TruncatedSearchWarning`, `AstrometryWarning`) are shown as `warning: ...`; third-party warnings (astropy, erfa, asdf) are hidden unless `--debug`; logging and warning filters are restored after each command.

## Active architectural decisions
- DEC-20261209-1636-hide-third-party-warnings [active] (SPEC-20261208-1848-roman-explorer-nucleo) — the CLI wraps each command in `warnings.catch_warnings()`, ignores everything except `OpenTelescopeWarning` unless `--debug`, and formats ours as `warning:` lines. Trade-off: a genuinely useful astropy warning is only seen with `--debug`.
- DEC-20261209-1636-catch-all-without-traceback [active] (SPEC-20261208-1848-roman-explorer-nucleo) — unexpected exceptions print one line and exit 1; the traceback needs `--debug` (FR-16).

- DEC-20261210-1813-install-test-two-modes [active] (SPEC-20261209-0845-release-pypi) — user 18:08: the install test runs offline in the default suite (uv tool install from the uv cache, skipped without it) and with pipx + network in a CI matrix on Linux/macOS/Windows; the criterion is evidenced by the CI run, not by a local pass that may be a skip. Trade-off: on a machine without the cached packages the default suite proves nothing about installation.
- DEC-20261210-1823-release-candidate-from-branch [active] (SPEC-20261209-0845-release-pypi) — user 18:23: the release pipeline is proven before close by publishing 0.1.0rc1 from the feature branch; `release.yml` accepts a pre-release (`aN`/`bN`/`rcN`) whose final version's changelog section still reads unreleased, requires a dated section for a final release and refuses `.dev` versions. Trade-off: a pre-release stays on PyPI forever (installed only with `--pre`).

## Alternatives considered and rejected
- SPEC-20261208-1848-roman-explorer-nucleo | `import click` for usage-error types — rejected at 2026-12-09 16:36. typer bundles its own click; catch `typer.TyperException` instead.

## Gotchas
- SPEC-20261208-1848-roman-explorer-nucleo | astropy/astroquery loggers wrap `warnings.showwarning` (2026-12-09 16:36) — filters set in-process tests do not prove a real process is quiet; keep the subprocess tests that run the installed `opentelescope` script.
- SPEC-20261208-1848-roman-explorer-nucleo | every `-o` must create its folder (2026-12-09 20:02) — BUG-01 (`search -o`) and review L-1 (`preview --axes -o`) were the same miss.
- SPEC-20261209-0845-release-pypi | pipx refuses a PIPX_HOME others can change (2026-12-10 18:12) — with umask 002 the `venvs/` it creates is group-writable and it aborts ("Cannot save pipx metadata"); the install test runs subprocesses with umask 022.
- SPEC-20261209-0845-release-pypi | hatchling's sdist takes every file git does not ignore (2026-12-10 18:17) — docs/ (SPEC evidence), .claude/, CI files: 9.5 MB; keep the `[tool.hatch.build.targets.sdist] include` list (it always adds `.gitignore`), guarded by `test_sdist_contents`.
- SPEC-20261209-0845-release-pypi | a skipped test exits 0 (2026-12-10 18:13) — `specctl verify` would mark a criterion whose only test was skipped; for evidence that can skip (install, network), mark after the CI run that cannot skip.
- SPEC-20261209-0845-release-pypi | a SPEC's git-ignored `tmp/` survives branch switches (2026-12-10 17:50) — on main, `specctl index`/`lint` then see the SPEC as active (PROGRAMS.md wrong, "main.md missing"); move it aside while working on another branch.
- SPEC-20261209-0845-release-pypi | never resolve dependencies against TestPyPI (2026-12-10 20:27) — anyone can upload any name there and pip picks the highest version across `--index-url` and `--extra-index-url`: the 0.1.0rc1 install check pulled a squatted `jmespath` sdist whose setup.py ran on the runners. `release.yml` downloads only our wheel (`--no-deps --only-binary=:all:`), `cmp`s it with the build artifact and installs it with dependencies from PyPI only.
- SPEC-20261209-0845-release-pypi | pip caches the `/simple/` index page for its max-age (2026-12-10 20:47) — retrying a download for a just-uploaded version re-reads the first, stale answer ("from versions: 0.1.0rc1" for 5 minutes); retry loops use `--no-cache-dir`.
- SPEC-20261208-1848-roman-explorer-nucleo | backticks in a double-quoted shell string are command substitutions (2026-12-09 20:02) — quote commit messages with single quotes.
