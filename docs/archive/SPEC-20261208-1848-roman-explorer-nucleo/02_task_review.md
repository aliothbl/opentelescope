# Review: Task 02 - `ids.py` — dataset ID parser

**Reviewer:** AI Code Reviewer
**Date:** 2026-12-09
**Task file:** 02_task.md
**Review cycle:** 2/3
**Status:** APPROVED

## Summary

Cycle 2 checks the fixes for the cycle 1 findings in `src/roman_explorer/ids.py` and `tests/test_ids.py`. The changes are uncommitted on top of `3c7a10d`. All five cycle 1 findings are resolved:

| Cycle 1 finding | Resolution | Verified |
|---|---|---|
| M1 — the part count blamed the wrong component | `parse_id` now checks prefix → visit_id → fields → exposure → detector → filter → suffix in order. The `part()` helper reports a missing part only after the earlier parts pass. | ✅ `...-0002...` → `visit_id` (24 characters), `...__0002...` → `exposure` (`''`), `nope` → `prefix` (`'n'`), `""` → `prefix`. All four are in the invalid table (`tests/test_ids.py:74-86`). The old `format` component was removed, and the docstring list matches. |
| L1 — direct construction skipped validation | `DatasetId.__post_init__` (`ids.py:82-103`) checks the numeric ranges per width, plus the detector and the filter. It reuses `_check_detector`/`_check_filter`, so `parse_id` and direct construction share one set of rules. | ✅ `TestDirectConstruction` (6 tests) |
| L2 — no rows for `segment`/`observation` | Rows added (`tests/test_ids.py:82-83`). Every sub-field of the visit ID now has an offset row. | ✅ |
| L3 — techspec deviation not recorded | Journal `decision` entry at 2026-12-09 07:08: slicing instead of regex, and `visit_id` as the component for length errors. | ✅ |
| L4 — no next-step hint for filenames | `_NOT_A_FILENAME` hint for an extra `_` suffix, plus `.ext` detection in `_check_filter`. `..._f158.asdf` now reports `suffix`, got `'.asdf'`, instead of a confusing `filter` error. The check is case-insensitive (`.ASDF` → `'.asdf'`). | ✅ three suffix rows |

No regressions: every cycle 1 table row still reports the same component, and the round-trip, case, dict-key and `group_key` tests are unchanged and pass. Results: `uv run pytest` 71 passed (51 in `test_ids.py`), `uv run mypy src` (strict) clean, ruff check and format clean.

I probed the new code with extra inputs: `r`, `r_0002_...`, a trailing `_`, a trailing `.`, `f999.asdf`, an embedded space and an empty detector (`__f158`). Each one names the right component. The only remaining items are three Low polish points on the new constructor validation and on how the `visit_id` message renders. None of them blocks.

The `main.md` criteria edits and the other journal entries are a user decision and were ignored as instructed.

## Files Reviewed

| File | Status | Findings |
|------|--------|----------|
| src/roman_explorer/ids.py | ✅ OK | 3 Low |
| tests/test_ids.py | ✅ OK | 0 |
| src/roman_explorer/errors.py (context, unchanged) | ✅ OK | 0 |

## Findings

### 🔴 Critical

No critical findings.

### 🟠 High

No high findings.

### 🟡 Medium

No medium findings.

### 🟢 Low

**L5 — `__post_init__` checks only some inputs that bypass the type hints** (`src/roman_explorer/ids.py:95`, `:143-157`)

The numeric check uses `isinstance(value, int)`, and `bool` is a subclass of `int`, so `DatasetId(program=True, ...)` is accepted (`repr` then shows `program=True`). A non-`str` detector or filter does not raise `InvalidDatasetId`: `detector=7` raises a bare `TypeError` from `detector[3:]`, and `filter=None` raises `AttributeError` from `.partition`. mypy strict already catches all of these at call sites, so this matters only for untyped callers. If you want the runtime check to be complete, use:

```python
if not (type(value) is int and 0 <= value < 10**width):
```

and add an `isinstance(detector, str)` guard at the top of `_check_detector` and `_check_filter`. Optional.

**L6 — The constructor's `expected` text does not mention the sign** (`src/roman_explorer/ids.py:99`)

`plan=-1` is rejected with `expected an integer of at most 2 digits, got '-1'`. Read literally, `-1` has at most 2 digits. Use `f"a non-negative integer of at most {width} digits"` instead. Optional.

**L7 — The `visit_id` description is quoted as if it were the received text** (`src/roman_explorer/ids.py:186`)

`got` holds `f"{len(visit_id)} characters: {visit_id}"`, and `InvalidDatasetId` formats it with `!r`. The message therefore reads `got '0 characters: '` or `got '20 characters:  0000…'`, so the count looks like part of the user's input. This behavior predates this cycle. A cleaner split is to move the count into `expected` and pass the raw fragment as `got`:

```python
raise fail("visit_id", f"{_VISIT_ID_EXPECTED}, found {len(visit_id)}", visit_id)
```

This would also need the `"18 characters"`/`"21 characters"`/`"24 characters"` fragments in the tests to change. Optional.

## ✅ Positive Highlights

- The M1 fix copies the suggested design: one small `part(index, component, after)` helper. The sequential checks read top to bottom in the same order as the ID, and the docstring states the guarantee ("the error names the first wrong one").
- `_check_detector` and `_check_filter` are shared by `parse_id` and `__post_init__`. This removes the risk that the two paths diverge, and canonical lower case is enforced on both (`filter="F158"` is rejected; tested).
- `__post_init__` builds its width table from `_VISIT_ID_FIELDS`, so the widths are still defined in one place only.
- The `.ext` detection in `_check_filter` sends `f158.asdf` to `suffix` but leaves `f999.asdf` as a `filter` error. This is correct, because the first wrong component is still the one named.
- The new test rows cover each of the cycle 1 reproductions exactly, and `TestDirectConstruction` checks both that a valid construction equals the parsed result and that each rejection names the right component.
- The L3 journal decision is specific (it gives both the reason and the unreachable PRD example), so QA will not read it as a gap.

## Standards Compliance

Standards source: CLAUDE.md (English code/messages, commands), `pyproject.toml` (`[tool.ruff]` line-length 100 with E/F/W/I/UP/B/SIM/RUF, `[tool.mypy] strict = true`), techspec "Data Models" (deviation recorded in the journal), and the style of the existing modules (`errors.py`, `config.py`). CONSTITUTION.md defines no principles yet.

| Standard | Status |
|----------|--------|
| Project code conventions (English, `from __future__ import annotations`, `__all__`, docstrings) | ✅ |
| Lint / format (`uv run ruff check . && uv run ruff format --check .`) | ✅ |
| Typecheck (`uv run mypy src`, strict) | ✅ |
| Project language/runtime (Python 3.11+, no new dependencies) | ✅ |
| Error model (`InvalidDatasetId`, names the first wrong component, plain-language hint) | ✅ (polish: L6, L7) |
| Techspec data model (`DatasetId` fields, `detector_num`, `group_key`, `raw`) | ✅ |
| Tests (`uv run pytest`: 71 passed; 51 in `test_ids.py`) | ✅ |

## Recommendations

1. Optional: tighten the constructor's runtime checks (L5) and its wording (L6).
2. Optional: move the character count out of the quoted `got` value in the `visit_id` error (L7).
3. Commit the task with the `Spec: SPEC-20261208-1848-roman-explorer-nucleo` trailer (R.17).

## Verdict

**APPROVED.** All cycle 1 findings (M1, L1–L4) are resolved and tested, and there are no regressions. The task meets its success criteria: `uv run pytest tests/test_ids.py` passes and mypy strict is clean. The three new Low items are optional polish and do not need another review cycle.
