# Review: Task 04 - `convert.py` — ASDF to FITS with SIP and WCSERRMX

**Reviewer:** AI Code Reviewer
**Date:** 2026-12-09
**Task file:** 04_task.md
**Review cycle:** 3/3
**Status:** APPROVED

## Summary

This cycle re-reviews the uncommitted work on top of `862b88d` after the cycle-2 fixes. Since cycle 2, the changes are in `src/roman_explorer/convert.py` (`sip_error_arcsec` NaN handling, `_output_path` check, warning text) and `tests/test_convert.py` (new classes `TestAxisOrder` and `TestErrorMeasurement`, a relative tolerance in the five-point test, and `TestReviewCycle1` renamed to `TestEdgeCases`). The other files in the task (`_meta.py`, `io.py`, `errors.py`, `conftest.py`, `techspec.md`) were re-checked and have no regression.

Results: `uv run pytest` gives **147 passed** (cycle 2: 142, plus the 5 new tests). The 328 warnings all come from third-party code (gwcs/astropy deprecations). `uv run mypy src` (strict, 8 files) is clean, and `ruff check` and `ruff format --check` are clean (17 files).

### Status of the cycle-2 findings

| Finding | Status | Verification |
|---|---|---|
| M1 x/y swap in the WCS code not caught; vacuous five-point tolerance | ✅ Resolved | `TestAxisOrder` pins the axes in three ways. (1) It spies on `gwcs.WCS.to_fits_sip` and asserts `bounding_box == ((0, nx-1), (0, ny-1))` on the 48×80 fixture. (2) It records the x/y maxima of the error grid. (3) It asserts `CRPIX1/2` at the 1-based image center. The five-point tolerance is now `errmax * (1 + 1e-5)`. That is relative and still covers rounding to 6 significant digits (≤ 5e-6 relative). The implementer's mutation claims were reproduced independently (see the probes below). |
| L1 `out="<file>/"` → raw `FileExistsError` | ✅ Resolved | `_output_path` (`convert.py:167-168`) raises `OutputExists("... is a file, not a directory")` before any filesystem side effect. Covered by `test_existing_file_given_as_directory`. |
| L2 SIP-side NaN hidden | ✅ Resolved | `sip_error_arcsec` (`convert.py:155-158`) now masks only where the gwcs is undefined. Any remaining non-finite separation returns `nan`, so `to_fits` warns and omits `WCSERRMX`. The docstring and the warning text are updated. Covered by `test_fits_side_nan_is_not_hidden`, which injects a single NaN on the FITS side. The bounding-box path (`test_bounding_box_nan_is_ignored`) still passes, so the cycle-1 H1 fix is intact. |
| L3 `TestReviewCycle1` name | ✅ Resolved | It is renamed to `TestEdgeCases`. A small leftover of the same kind is noted in L1 below. |

### Probes in this cycle

Each mutation was applied to a scratch copy of `src/` and `tests/` and run with the project venv, with `PYTHONPATH` pointing at the copy (the import path was confirmed). No repository file was changed.

| Mutation in `convert.py` | Tests that fail |
|---|---|
| Swap `nx`/`ny` in the `to_fits_sip` `bounding_box` | 2: `test_sip_fit_bounding_box`, `test_fits_wcs_center_matches_gwcs_center` |
| Swap `nx`/`ny` in the `sip_error_arcsec` grid | 1: `test_error_grid_spans_x_then_y` |
| Both swaps | 4: the three above plus `test_wcserrmx_and_five_points[l2_rect_path]` (the relative tolerance now catches it; in cycle 2 it passed) |
| Revert L2 (drop every non-finite separation) | 1: `test_fits_side_nan_is_not_hidden` |

These results match the implementer's report. The axis order and the NaN policy are now guarded by tests.

## Files Reviewed

| File | Status | Findings |
|------|--------|----------|
| `src/roman_explorer/convert.py` | ✅ OK | 1 Low |
| `src/roman_explorer/_meta.py` | ✅ OK | 0 |
| `src/roman_explorer/io.py` | ✅ OK (no regression) | 0 |
| `src/roman_explorer/errors.py` | ✅ OK | 0 |
| `tests/test_convert.py` | ✅ OK | 1 Low |
| `tests/conftest.py` | ✅ OK | 0 |
| `techspec.md` | ✅ OK | 0 |

## Findings

### 🔴 Critical

No critical findings.

### 🟠 High

No high findings.

### 🟡 Medium

No medium findings.

### 🟢 Low

**L1 — Test placement and a hardcoded shape** (`tests/test_convert.py:358`, `:316`). `test_existing_file_given_as_directory` is an output-path test, but it sits in `TestErrorMeasurement`. It belongs in `TestOutput` or `TestEdgeCases`, next to `test_new_directory_with_trailing_slash`. In `test_error_grid_spans_x_then_y`, the bounding box `((0, 79), (0, 47))` is hardcoded, while the next lines derive `nx`/`ny` from `RECT_SHAPE`. Use `((0, nx - 1), (0, ny - 1))` with `ny, nx = RECT_SHAPE` so that the fixture has one source of truth. Optional.

**L2 — Ambiguous pronoun in the warning text** (`convert.py:106-108`). "...or the FITS WCS is undefined where **it** is defined" reads as self-referential. Suggested text: `"... or the FITS WCS is undefined where the original WCS is defined"`. The test matches only `"could not be measured"`, so the change is safe. Optional.

## ✅ Positive Highlights

- **The axis tests are deterministic and cheap.** They do not depend on the fit quality, which on undistorted or cubic fixtures could not expose a transposition. Instead, they assert the bbox argument, the grid extent and the resulting `CRPIX`. Every swap now fails a test, and the combined swap also fails the end-to-end five-point check.
- **The relative tolerance is principled.** `1e-5` is just above the rounding to 6 significant digits, so the five-point test can no longer hide errors that are 30× smaller than an absolute slack.
- **The L2 policy matches the "write, but warn" contract.** Gwcs-undefined points (the legitimate bounding box) are still ignored. A broken SIP can no longer look accurate, and the test injects exactly one NaN to prove it.
- **The L1 check runs before any side effect** (`mkdir`, open, fit) and raises the package error that task 8.0 will render.
- **The mutation claims were honest.** All three were reproduced exactly.

## Standards Compliance

Standards source: CLAUDE.md (project block, stack, English-only public repo), `[tool.ruff]` / `[tool.mypy]` (strict) / `[tool.pytest]` in `pyproject.toml`, techspec "Conventions", and the style of `io.py`. CONSTITUTION.md has no principles filled in.

| Standard | Status |
|----------|--------|
| Project code conventions (module docstring, `__all__`, module logger, no handler) | ✅ |
| Logging/warnings per techspec (INFO for `WCSERRMX`, `AstrometryWarning`/`NoWcsWarning`) | ✅ |
| Lint / format (ruff check + format) | ✅ |
| Typecheck (mypy strict on `src`) | ✅ |
| Project language/runtime (Python 3.11+, English) | ✅ |
| Error handling (package errors only, readable) | ✅ |
| Tests (subtask 4.5 checklist, cycle-1/2 regressions, axis order, `io` non-regression) | ✅ 147 passed; the mutations were verified |
| Docs (techspec deviations) | ✅ |

## Recommendations

1. L1 (optional): move `test_existing_file_given_as_directory` into `TestOutput`, and derive the bbox in `test_error_grid_spans_x_then_y` from `RECT_SHAPE`.
2. L2 (optional): reword the "could not be measured" warning to remove the ambiguous "it".

## Verdict

**APPROVED.** All cycle-2 findings (M1, L1–L3) are resolved and tested. Every claimed mutation result was reproduced independently, and the relative tolerance now also catches the combined swap that passed in cycle 2. There is no regression: 147 tests pass, mypy strict and ruff are clean, and the cycle-1 fixes (H1 bounding-box NaN, atomic write, input protection) still hold. The two remaining Lows are cosmetic and do not block the commit.
