# Feature: cli

**Keywords:** roman, typer, search, download, info, preview, to-fits, exit code, warnings, logging, --debug, --verbose
**Main files:**
  - src/roman_explorer/cli.py
  - pyproject.toml (`[project.scripts] roman = "roman_explorer.cli:app"`)
  - tests/test_cli.py
**Summary:** The `roman` command line (typer): `search`, `download`, `info`, `preview`, `to-fits` over the archive/io/viz APIs, with readable `error:`/`warning:`/`info:` messages, exit codes and no traceback unless `--debug`.

## Specs for this feature
### Completed
- SPEC-20261208-1848-roman-explorer-nucleo | 2026-12-09 | `12c2cef` | roman-explorer core
- SPEC-20261210-1711-mission-providers-mast | 2026-12-10 | `821c2fb` | `roman missions` and `--mission` on search/download
- SPEC-20261210-1713-output-polish | 2026-12-10 | `1782431` | output polish: plurals, one line per download, matplotlib with_extremes
### Planned (future/)
- (none in `future/` on this branch; a CLI rename to `roman-get` is part of the phase-2 drafts on branch `docs/phase2-specs`)

## Current state
Global options: `--version`, `-v/--verbose` (INFO progress), `--debug` (DEBUG + tracebacks). Commands:
- `search` — `--target`, `--ra/--dec/--radius`, `--program`, `--filter`, `--level L1|L2|L3`, `--limit`, `--refresh`, `-o FILE.ecsv` (folder created; existing file refused unless `--overwrite`, checked before querying MAST). At least one of target/coordinates/program/filter is required. Prints a short table and the row count.
- `download IDS... | --from TABLE.ecsv` — `--dest DIR`, `--level`; prints the downloaded paths on stdout; progress bar only on a TTY.
- `info FILE` — level, filter, detector, exposure time, center, shape, unit.
- `preview FILE -o OUT.png` — `--stretch`, `--pmin/--pmax`, `--cmap`, `--size`, `--axes/--no-axes` (axes figure at 150 dpi, or the bare reduced PNG); folder created in both modes.
- `to-fits FILE -o OUT.fits|DIR/` — `--overwrite` (a FITS input is refused: JWST/HST products are already FITS).
- `missions` — table of missions with status (available: roman, jwst, hst; planned: tess, gaia, euclid, sdss, rubin) (SPEC-20261210-1711).
- `--mission roman|jwst|hst` on `search` (default roman, plus `--instrument`) and `download` (default: the table's mission, else roman); a planned mission exits 1 with `MissionNotAvailable`. `info`/`preview` open JWST/HST FITS. An HST search answered by the CAOM fallback prints `warning: ... the results come from the MAST Observations catalog instead`.

Errors: `RomanExplorerError`/`OSError` → `error: ...`, exit 1; `ValueError` → usage error, exit 2; typer usage errors exit 2; anything else → "unexpected error (...); run with --debug for details", exit 1. Output: our warnings (`RomanExplorerWarning` subclasses, e.g. `TruncatedSearchWarning`, `AstrometryWarning`) are shown as `warning: ...`; third-party warnings (astropy, erfa, asdf) are hidden unless `--debug`; logging and warning filters are restored after each command.

## Active architectural decisions
- DEC-20261209-1636-hide-third-party-warnings [active] (SPEC-20261208-1848-roman-explorer-nucleo) — the CLI wraps each command in `warnings.catch_warnings()`, ignores everything except `RomanExplorerWarning` unless `--debug`, and formats ours as `warning:` lines. Trade-off: a genuinely useful astropy warning is only seen with `--debug`.
- DEC-20261209-1636-catch-all-without-traceback [active] (SPEC-20261208-1848-roman-explorer-nucleo) — unexpected exceptions print one line and exit 1; the traceback needs `--debug` (FR-16).

## Alternatives considered and rejected
- SPEC-20261208-1848-roman-explorer-nucleo | `import click` for usage-error types — rejected at 2026-12-09 16:36. typer bundles its own click; catch `typer.TyperException` instead.

## Gotchas
- SPEC-20261208-1848-roman-explorer-nucleo | astropy/astroquery loggers wrap `warnings.showwarning` (2026-12-09 16:36) — filters set in-process tests do not prove a real process is quiet; keep the subprocess tests that run the installed `roman` script.
- SPEC-20261208-1848-roman-explorer-nucleo | every `-o` must create its folder (2026-12-09 20:02) — BUG-01 (`search -o`) and review L-1 (`preview --axes -o`) were the same miss.
- SPEC-20261208-1848-roman-explorer-nucleo | backticks in a double-quoted shell string are command substitutions (2026-12-09 20:02) — quote commit messages with single quotes.
