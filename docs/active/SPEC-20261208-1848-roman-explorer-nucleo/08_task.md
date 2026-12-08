# Task 8.0: `cli.py` — `roman` commands

<critical>Read prd.md and techspec.md in this folder; without that reading the task is invalid</critical>

## Overview

A thin `typer` layer over the public functions, with the commands `search`, `download`, `info`, `preview` and `to-fits`, per-command help, readable messages and correct exit codes.

<skills>
### Standard Skills Compliance

- `sdd-run-task` / `sdd-task-reviewer`.
</skills>

<requirements>
- FR-15: commands equivalent to FR-1, FR-2, FR-10, FR-13/FR-14 and FR-11, with the options from the techspec table ("API Endpoints").
- FR-16: `--help` on each command; error → non-zero exit code and message without a stack trace (`--debug` shows the trace); usage error → code 2.
- PRD, Accessibility: state does not depend on color alone (`error:`/`warning:` prefixes).
</requirements>

## Subtasks

- [ ] 8.1 Global callback: `--version`, `-v` (INFO), `--debug` (DEBUG + traceback), logging configuration to stderr.
- [ ] 8.2 Error translator: `RomanExplorerError` → `error: <message>` on stderr + `typer.Exit(1)`.
- [ ] 8.3 `search` (prints the table; `-o` writes ECSV) and `download` (IDs or `--from table.ecsv`; prints the paths).
- [ ] 8.4 `info` (`summary` for L2/L3; `read_meta` summary for L1).
- [ ] 8.5 `preview` (`-o` required; `--axes` uses `preview` + `savefig`, `--no-axes`/default uses `save_png`) and `to-fits`.
- [ ] 8.6 Tests `tests/test_cli.py` with `CliRunner` over the fixtures and the fake MAST: one happy path per command, `--help` for all, invalid ID, missing file, MAST exhausted (code 1, no `Traceback`), `--debug` with traceback.

## Implementation Details

See techspec.md: "API Endpoints" (command table) and "Monitoring and Observability" (CLI log levels).

## Success Criteria

- `uv run pytest tests/test_cli.py` passes (`CLI` criterion in main.md).
- `uv run pytest -m "not remote"`, ruff and mypy pass with the full suite.

## Task Tests

- [ ] Unit tests (`test_cli.py`)
- [ ] Integration tests: `download → info → preview → to-fits` flow in sequence via `CliRunner` with the fake MAST
- [ ] E2E: the real flow is the manual test (task 9.0)

<critical>ALWAYS CREATE AND RUN THE TASK TESTS BEFORE CONSIDERING IT DONE</critical>

## Relevant Files

- `src/roman_explorer/cli.py` and the modules it calls
- `tests/test_cli.py`, `tests/fakes.py`
