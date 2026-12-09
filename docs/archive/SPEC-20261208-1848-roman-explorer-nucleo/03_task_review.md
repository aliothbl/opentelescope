# Review: Task 03 - `io.py` + synthetic ASDF fixtures

**Reviewer:** AI Code Reviewer
**Date:** 2026-12-09
**Task file:** 03_task.md
**Review cycle:** 2/3
**Status:** APPROVED

## Summary

Cycle 2 checks the fixes for the cycle 1 findings (H1, H2, M1, L1–L6). All changes are still uncommitted on top of `f0f7621`: `src/roman_explorer/io.py`, `src/roman_explorer/errors.py`, `tests/conftest.py`, `tests/test_io.py`, `pyproject.toml` and `techspec.md`.

Results: `uv run pytest` 108 passed. The 140 warnings are all gwcs `AstropyDeprecationWarning` (third-party). `uv run mypy src` (strict) is clean, and `ruff check` and `ruff format --check` are clean.

Every finding is fixed. I checked the two High fixes independently with mutation runs from a scratch script that patched the module in memory, so no repository file was changed:

- **H1:** I replaced `_open` with the leaky `rdm.open(path)` version, and `test_no_file_left_open` **fails**. The failure comes from the warnings path: `ResourceWarning: unclosed file ... plain.asdf` is wrapped in `PytestUnraisableExceptionWarning`, which is now an error. The `/proc/self/fd` count adds a second check that does not rely on warnings. The guard now works.
- **H2:** I changed `_level` back to "anything else is L1", and both `TestNotAWfiImage::test_open_image_and_summary_reject[flat|catalog]` **fail**. The tests now pin the classification.

I also probed models that the suite does not cover:

| Model | `open_image` / `summary` | `read_meta` |
|---|---|---|
| `RampModel` | `UnsupportedLevel` "not a WFI L1/L2/L3 image product" | ok |
| `MosaicSourceCatalogModel` | `UnsupportedLevel` "not a WFI L1/L2/L3 image product" | ok |
| `AssociationsModel` | `UnsupportedLevel` "not a WFI L1/L2/L3 image product" | `UnsupportedLevel` "has no metadata" |

A file with mode `000` gives `UnreadableFile` "... cannot be read as a Roman data product (PermissionError ...)". No path raises an exception from outside the package. No regressions were found. Only three minor Low notes remain.

### Fix verification

| Cycle 1 finding | Fix | Status |
|---|---|---|
| H1: the leak test cannot fail | `pyproject.toml` adds `error::pytest.PytestUnraisableExceptionWarning`, with a comment that says why. `test_no_file_left_open` (`tests/test_io.py:75-101`) covers L2, L3, `read_meta(L1)`, `summary`, `UnsupportedLevel` (L1 and catalog) and `UnreadableFile` (plain ASDF). It warms up first, then runs 3 iterations, calls `gc.collect()` and compares the fd count on Linux. | ✅ Verified by mutation |
| H2: non-image products called "L1" or raising `AttributeError` | `_level` (`io.py:259-268`) treats only `ScienceRawModel` as L1. Any other model raises `UnsupportedLevel`. `read_meta` (`io.py:187-189`) raises `UnsupportedLevel` when the model has no `meta`. New `flat`/`catalog` fixtures and the `TestNotAWfiImage` tests check that the error is raised and that "raw ramps" does not appear in the message. | ✅ Verified by mutation and probe |
| M1: `UnreadableFile` wording | `io.py:251-255` says "cannot be read as a Roman data product (…); it may not be a Roman ASDF file, or it may need a newer roman_datamodels". The `match=` patterns in the tests are updated. | ✅ |
| L1: a directory reported as "no such file" | The function checks `exists()` and then `is_file()`, which gives "not a file". `test_directory` covers it. | ✅ |
| L2: techspec not updated | `techspec.md` "Data Models" has a deviations block with a timestamp: derived L3 `dq` (and the derived DQ HDU in `convert`), nested `meta`, `ImageSummary.path`/`center_source`, placeholders, L1 = `ScienceRawModel` only, `UnreadableFile`, and asdf-first opening. | ✅ |
| L3: NaN in "JSON-serializable" metadata | `_plain` maps non-finite floats to `None`. This includes `np.float32` (through `.item()`), ndarrays (through `.tolist()`) and `Quantity.value`. `test_plain_maps_non_finite_floats_to_none` checks it with `json.dumps(..., allow_nan=False)`. | ✅ |
| L4: `apply_dq` in L2 vs L3 | The `RomanImage` docstring (`io.py:72-73`) explains it. | ✅ |
| L5: `center_source` for L3 | `test_l3_fields` asserts `center_source == "wcs"`. | ✅ |
| L6: hard-coded flag value | `SATURATED = int(dqflags.SATURATED)`. | ✅ |

Correction to cycle 1: my L2 text said `convert` was task 5.0. It is task **4.0** (`tasks.md`), and the techspec deviations block correctly says 4.0.

## Files Reviewed

| File | Status | Findings |
|------|--------|----------|
| src/roman_explorer/io.py | ✅ OK | 2 Low |
| tests/test_io.py | ✅ OK | 1 Low |
| tests/conftest.py | ✅ OK | 0 |
| src/roman_explorer/errors.py | ✅ OK | 0 |
| pyproject.toml | ✅ OK | 0 |
| docs/active/SPEC-20261208-1848-roman-explorer-nucleo/techspec.md | ✅ OK | 0 |

## Findings

### 🔴 Critical

No critical findings.

### 🟠 High

No high findings.

### 🟡 Medium

No medium findings.

### 🟢 Low

**N1: Article in the `_level` message** (`io.py:266-268`). The f-string `"is a {type(model).__name__}"` produces "assoc.asdf is a AssociationsModel". Suggestion: drop the article, as in `f"{path.name} ({type(model).__name__}) is not a WFI L1/L2/L3 image product"`, which is also the pattern `read_meta` already uses at line 189. If you change it, update `match=` in `TestNotAWfiImage`.

**N2: The `read_meta` "has no metadata" branch is untested** (`io.py:187-189`). My probe shows that `AssociationsModel` (`maker_utils.mk_associations()`) reaches this branch and raises `UnsupportedLevel` correctly, but no test covers it. A refactor could bring back the raw `AttributeError` without any test failing. Suggestion: add an `"assoc"` writer to `roman_files` and one test, `pytest.raises(UnsupportedLevel, match="has no metadata")`.

**N3: `RampModel` is now "not a WFI L1/L2/L3 image product"** (`io.py:264`). This follows from the explicit decision "only `ScienceRawModel` is L1", which is recorded in the techspec, so it is not a defect. A user who opens a `RampModel` (an intermediate romancal product, still in ramp form) is not told to use romancal, though. Optional: add `dm.RampModel` to the L1 branch, or add a hint to the generic message. If you leave it as is, no action is needed.

## ✅ Positive Highlights

- The H1 fix makes the leak guard real, and it is checked in two independent ways: the unraisable warning turned into an error, and the fd count with a warm-up before the baseline. The `pyproject.toml` comment explains why both filters are needed. Every later test in the suite now gets the same protection for free.
- The mutation checks claimed by the implementer were reproduced, and they hold.
- H2 was fixed by classifying explicitly, not by catching `AttributeError`. The decision is documented in the techspec, and the tests also assert what the message must **not** say ("raw ramps").
- `_plain` handles non-finite values at the float level, so NumPy scalars, arrays and quantities all go through the same rule. The test uses `allow_nan=False`, the strict form.
- The techspec deviations block tells tasks 4.0, 5.0 and 8.0 exactly what changed, including that the L3 DQ HDU holds derived flags.
- The fixture factory (`roman_files`) stays lazy, and the new `flat`/`catalog`/`plain` files can be reused by the CLI tests in task 8.0.

## Standards Compliance

Standards source: CLAUDE.md (English code and docs, stack), `pyproject.toml` (`[tool.ruff]` line-length 100 with E/F/W/I/UP/B/SIM/RUF, `[tool.mypy] strict`, pytest `filterwarnings`), the established style of `ids.py`/`errors.py`, and the techspec. CONSTITUTION.md has no principles yet. The fallback list was not needed.

| Standard | Status |
|----------|--------|
| Project code conventions (English, docstrings, `from __future__`, `__all__`, package errors) | ✅ |
| Lint / format (ruff check + format) | ✅ |
| Project language/runtime (Python 3.11, mypy strict) | ✅ |
| Techspec interfaces and documented deviations | ✅ |
| Error contract (`RomanExplorerError` for user-facing failures) | ✅ (verified on L1, flat, catalog, mosaic catalog, ramp, associations, plain ASDF, text file, directory, missing file, no permission) |
| Tests (FR-7..FR-10, unreadable files, no open handles) | ✅ (one branch is uncovered, see N2) |

## Recommendations

1. N2: add one test for `read_meta` on a model without `meta` (`mk_associations`).
2. N1: fix the article in the `_level` message.
3. N3: optional, decide whether `RampModel` should get the romancal hint.

None of these block the task. They can be done before the task 3.0 commit or folded into task 8.0.

## Verdict

**APPROVED.** H1 and H2 are fixed and verified by mutation: each of the new tests fails when its fix is reverted. M1 and L1–L6 are fixed, and no regressions were found. The suite is green (108 passed), and mypy strict and ruff are clean. All of the task's success criteria are now actually checked, including "no file stays open". Only three minor Low notes remain. Next step: commit task 3.0 with the trailer `Spec: SPEC-20261208-1848-roman-explorer-nucleo`, and mark the subtasks and the `io` criterion through `specctl`.
