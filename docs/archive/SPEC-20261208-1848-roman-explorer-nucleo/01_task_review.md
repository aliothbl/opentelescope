Note: cycle 1 (pre-translation, Portuguese version) was APPROVED WITH OBSERVATIONS (1 Medium, 7 Low); this file is cycle 2.

# Review: Task 01 - Project skeleton, environment and CI

**Reviewer:** AI Code Reviewer
**Date:** 2026-12-08
**Task file:** 01_task.md
**Review cycle:** 2/3
**Status:** APPROVED WITH OBSERVATIONS

## Summary

Cycle 2 re-reviews the whole task after two changes: (1) the user's decision of 2026-12-08 20:18 to have the whole project in English (code, messages, docs, manifest `lang: "en"`), and (2) the fixes for the cycle-1 findings. Old journal LOG entries remaining in Portuguese (append-only rule) and the verbatim `intake/` are expected and are not findings.

Status of the cycle-1 findings:

| Cycle-1 finding | Status in cycle 2 |
|---|---|
| M1 `.gitignore` unanchored `data/` | Fixed: `/data/` (line 5). `git check-ignore` matches `data/x` and no longer matches `tests/data/x.json`. |
| L1 `remote` branch of the network block untested | Fixed: `test_remote_tests_are_not_blocked` (pytester). Mutation-checked: forcing the fixture to patch remote tests makes it fail. See new L1 (docstring wording). |
| L2 generic exception assertions | Fixed for the socket test (`pytest.raises(NetworkBlocked)`); the HTTP test now asserts `NetworkBlocked` explicitly (see new L2, cosmetic). |
| L3 redundant `--help` assertion | Fixed (`"Roman WFI" in result.output`). |
| L4 useless `# type: ignore` | Fixed (`dict[str, Any]`, no ignore). |
| L5 `lint` label without `ruff format --check` | Open, pending user decision (carried as L3). |
| L6 CI triggers / action pinning | Open (carried as L4). |
| L7 CLI test inside `test_config.py` | Open, belongs to task 8.0 (carried as L5). |

The translation is complete for the task files: no Portuguese residue in `src/`, `tests/`, `.github/`, `pyproject.toml`, `README.md` or `.gitignore`. Error messages, docstrings, CLI help and the pytest marker description are in English.

All success criteria were re-verified: `uv run ruff check .` (All checks passed), `uv run ruff format --check .` (10 files already formatted), `uv run mypy src` (strict, no issues in 4 files), `uv run pytest` (20 passed, 0.22 s) on Python 3.11, and also `uv sync --locked` + pytest + mypy on Python 3.12 in a throwaway venv outside the project (offline, 20 passed); `uv run roman --version` prints `roman-explorer 0.1.0.dev0`; `uv lock --check` OK (83 packages); `ci.yml` exists; `LICENSE` contains "BSD 3-Clause"; no `*.asdf`/`*.fits` trackable; `docs-gate.yml` untouched. Only Low observations remain.

## Files Reviewed

| File | Status | Findings |
|------|--------|----------|
| pyproject.toml | ✅ OK | 0 |
| uv.lock | ✅ OK | 0 |
| .gitignore | ✅ OK (M1 fixed) | 0 |
| LICENSE | ✅ OK | 0 |
| README.md (stub; content belongs to task 9.0) | ✅ OK | 0 |
| .github/workflows/ci.yml | ⚠️ Issues | 1 (Low, carried) |
| docs/.spec-system.json | ⚠️ Issues | 1 (Low, carried, user decision) |
| src/roman_explorer/__init__.py | ✅ OK | 0 |
| src/roman_explorer/errors.py | ✅ OK | 0 |
| src/roman_explorer/config.py | ✅ OK | 0 |
| src/roman_explorer/cli.py | ✅ OK | 0 |
| tests/__init__.py | ✅ OK | 0 |
| tests/conftest.py | ✅ OK | 0 |
| tests/test_config.py | ⚠️ Issues | 3 (Low; one carried) |

## Findings

### 🔴 Critical

No critical findings.

### 🟠 High

No high findings.

### 🟡 Medium

No medium findings.

### 🟢 Low

**L1. `tests/test_config.py:97-117` — the pytester test is correct, but its docstring overstates what it checks.**
The inner test runs in-process while the outer test's own `_block_network` fixture is active, so `REAL = socket.create_connection` (captured at inner-module import) is the *outer* guard, not the real socket function. What the test actually proves is "the fixture does not patch `remote` tests and does patch the others", which is exactly the branch logic under test (confirmed by mutation: replacing the `remote` check with `if False:` makes `test_remote` fail). Only the wording is misleading. Suggested fix, wording only:
```python
"""A ``remote`` test is left unpatched by the network block; other tests are patched."""
```
(Alternatively, `pytester.runpytest_subprocess(...)` would make `REAL` the genuine function, at the cost of a subprocess.)

**L2. `tests/test_config.py:88-95` — the defensive branch in `test_http_blocked` is dead code.**
`urllib.request` only wraps `OSError` in `URLError`; `NetworkBlocked` is a `RuntimeError`, so it always propagates unwrapped and the `getattr(err, "reason", None)` branch never applies. It is harmless and the assertion is now specific, so this is optional. Simpler equivalent:
```python
def test_http_blocked(self) -> None:
    with pytest.raises(NetworkBlocked):
        urllib.request.urlopen("https://mast.stsci.edu", timeout=1)
```

**L3 (carried from cycle-1 L5). `docs/.spec-system.json:10` vs `.github/workflows/ci.yml:33-35` — the local `lint` gate does not include `ruff format --check`.**
CI runs `uv run ruff format --check .`; the `lint` label (consumed by hooks and `verify:`) is only `uv run ruff check .`. It passes today, but unformatted code would pass the local gate and fail in CI. The label was defined literally by subtask 1.9, so changing it is the user's decision (R.6.2). Option: `"lint": "uv run ruff check . && uv run ruff format --check ."`.

**L4 (carried from cycle-1 L6). `.github/workflows/ci.yml:3-5,23,26` — workflow details.**
(a) `push` + `pull_request` without filters runs the matrix twice on branches with an open PR; restrict `push` to `branches: [main]` if that bothers you. (b) Actions pinned by tag (`@v4`, `@v6`), not by SHA. Neither is a task requirement.

**L5 (carried from cycle-1 L7). `tests/test_config.py:120-129` — `TestCliSkeleton` lives in `test_config.py`.**
Acceptable for this task (planned files are `conftest`/`test_config`); move it to `tests/test_cli.py` when task 8.0 creates that file.

## ✅ Positive Highlights

- Every actionable cycle-1 finding was fixed with minimal, targeted changes; the `.gitignore` fix (`/data/`) keeps the techspec fixture `tests/data/roman_wfi_columns.json` committable while `*.asdf`/`*.fits` still protect against data anywhere.
- The new pytester test genuinely guards the `remote` branch of the network block (it fails under mutation), and it reuses the real `conftest.py` content instead of a copy of the logic, so it cannot drift from the fixture.
- `tests/__init__.py` + `from .conftest import NetworkBlocked`: pytest imports the conftest as `tests.conftest`, so the class in the test and the one raised by the fixture are the same object (the `pytest.raises(NetworkBlocked)` assertion passes on both 3.11 and 3.12).
- Clean translation: consistent English across docstrings, error messages (`InvalidDatasetId` message ready for FR-6), CLI help, comments and the CI step names, with no functional changes slipped in.
- Unchanged strengths from cycle 1: PEP 639 metadata, dynamic version, `addopts -m 'not remote'`, `error::ResourceWarning`, frozen and validated `Settings` with the token kept out by construction, `NullHandler` in the library, environment isolation in `conftest.py`, CI with `permissions: contents: read`, `concurrency` and `uv sync --locked`, and the asdf deviation recorded per the techspec fallback.

## Standards Compliance

Standards source: the project's CLAUDE.md / RULES.md (temporary files, `Spec:` trailer), CONSTITUTION.md, `[tool.ruff]`/`[tool.mypy]`/`[tool.pytest.ini_options]` in `pyproject.toml`, the SPEC's techspec, and the user decision of 2026-12-08 20:18 (English everywhere); fallback list only for the rest.

| Standard | Status |
|----------|--------|
| Project code conventions | ✅ |
| Project language (English, decision 2026-12-08 20:18) | ✅ |
| Lint / format (`uv run ruff check .`, `uv run ruff format --check .`) | ✅ (local label lacks format check, L3) |
| Project language/runtime (Python >=3.11; 3.11 and 3.12 verified) | ✅ |
| Typecheck (`uv run mypy src`, strict) | ✅ |
| Network blocked in the default suite (FR-17), including the `remote` exception | ✅ |
| Credential in memory only (FR-5 base) | ✅ |
| CI 3.11/3.12 on push and PR (FR-19) | ✅ |
| BSD-3-Clause LICENSE (FR-18 part) | ✅ |
| Data outside the repository, test fixtures committable | ✅ |
| Tests (20 passing on 3.11 and 3.12) | ✅ |

## Recommendations

1. Ask the user whether the `lint` label should include `ruff format --check` to align the local gate with CI (L3); do not change it without that answer.
2. Optional, cosmetic: fix the pytester test docstring (L1) and simplify `test_http_blocked` to `pytest.raises(NetworkBlocked)` (L2).
3. Optional: review CI triggers/pins (L4); move `TestCliSkeleton` in task 8.0 (L5).

## Verdict

APPROVED WITH OBSERVATIONS. No Critical, High or Medium findings; all task success criteria pass on Python 3.11 and 3.12, the English translation is complete for the task files, and every actionable cycle-1 finding was fixed. The remaining items are Low; L3 awaits a user decision and the rest can be done now or in the tasks that touch those files. The task can be closed.
