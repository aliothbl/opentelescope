# Task 1.0: Project skeleton, environment and CI

<critical>Read prd.md and techspec.md in this folder; without that reading the task is invalid</critical>

## Overview

Create the package base so the next tasks have somewhere to write code, a local lint/types/tests gate, and CI. At the end, `uv run pytest` runs (with a smoke test), ruff and mypy pass, and the `ci.yml` workflow exists.

<skills>
### Standard Skills Compliance

- `sdd-run-task` / `sdd-task-reviewer`: execution and review cycle.
- Context7 unavailable: confirm the versions with `uv lock` and by reading the wheels (techspec, "Technical Dependencies").
</skills>

<requirements>
- FR-17: the default suite does not access the network (`autouse` fixture blocking sockets; `remote` marker registered; `addopts = -m "not remote"`).
- FR-19: CI with ruff, mypy and pytest on Python 3.11 and 3.12, on every push and pull request.
- FR-18 (part): BSD-3-Clause LICENSE.
- FR-5 (base): `config.mast_token()` reads `MAST_API_TOKEN` in memory only.
- The user authorized (2026-12-08 19:22) installing uv for their user and `uv python install 3.11`.
- All code, messages and docs in English (user decision 2026-12-08 20:18).
</requirements>

## Subtasks

- [x] 1.1 Install uv (official installer, `~/.local/bin`) and `uv python install 3.11`; record the versions in the journal. (2026-12-08 20:55, commit `1dc11c7`)
- [x] 1.2 `pyproject.toml`: hatchling, `requires-python >=3.11`, dependencies and bounds from the techspec, empty `color`/`catalog` extras, `dev` group (pytest, ruff, mypy), script `roman = "roman_explorer.cli:app"`, ruff, mypy (`strict` on `src`, ignore_missing_imports for libs without stubs) and pytest configuration (`remote` marker, `addopts`). (2026-12-08 20:55, commit `1dc11c7`)
- [x] 1.3 `uv lock` and `uv sync`; if `roman_datamodels` 0.22 rejects asdf 5.x, record the resolved pair in the journal (`decision`). (2026-12-08 20:55, commit `1dc11c7`)
- [x] 1.4 `src/roman_explorer/__init__.py` (with `__version__`), `errors.py` (hierarchy from the techspec) and `config.py` (`Settings` and cache directory resolution: parameter > `ROMAN_EXPLORER_CACHE` > `XDG_CACHE_HOME` > `~/.cache/roman-explorer`; `repr` without the token). (2026-12-08 20:55, commit `1dc11c7`)
- [x] 1.5 Minimal `cli.py` (`typer` app with `--version`) so the entry point exists. (2026-12-08 20:55, commit `1dc11c7`)
- [x] 1.6 `.gitignore`: `data/`, `*.asdf`, `*.fits`, `.venv/`, `__pycache__/`, `.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/`. (2026-12-08 20:55, commit `1dc11c7`)
- [x] 1.7 BSD-3-Clause `LICENSE` (holder Alioth Latour, 2026). (2026-12-08 20:55, commit `1dc11c7`)
- [x] 1.8 `.github/workflows/ci.yml`: 3.11/3.12 matrix, `astral-sh/setup-uv`, `uv sync --locked`, ruff, mypy, pytest. Do not touch `docs-gate.yml`. (2026-12-08 20:55, commit `1dc11c7`)
- [x] 1.9 Fill `commands` in `docs/.spec-system.json`: test=`uv run pytest`, typecheck=`uv run mypy src`, lint=`uv run ruff check .`. (2026-12-08 20:55, commit `1dc11c7`)
- [x] 1.10 Tests: `tests/conftest.py` with the network block; `tests/test_config.py` (cache precedence, token read from the environment and absent from `repr`, socket blocked outside `remote`). (2026-12-08 20:55, commit `1dc11c7`)

## Implementation Details

See techspec.md: "Component Overview" (config, errors), "Technical Dependencies" (versions), "Build Order" item 1 and "Monitoring and Observability" (logger without a handler in the library).

## Success Criteria

- `uv run ruff check .`, `uv run mypy src` and `uv run pytest` pass locally.
- `uv run roman --version` prints the version.
- `test -f .github/workflows/ci.yml` and `grep -q "BSD 3-Clause" LICENSE` pass.
- No `*.asdf` or `*.fits` trackable by git.

## Task Tests

- [x] Unit tests (`test_config.py`) (2026-12-08 20:55, commit `1dc11c7`)
- [x] Integration tests (entry point `roman --version` via `CliRunner`) (2026-12-08 20:55, commit `1dc11c7`)
- [x] E2E: not applicable (2026-12-08 20:55, commit `1dc11c7`)

<critical>ALWAYS CREATE AND RUN THE TASK TESTS BEFORE CONSIDERING IT DONE</critical>

## Relevant Files

- `pyproject.toml`, `uv.lock`, `.gitignore`, `LICENSE`, `.github/workflows/ci.yml`, `docs/.spec-system.json`
- `src/roman_explorer/{__init__,errors,config,cli}.py`
- `tests/{conftest,test_config}.py`
