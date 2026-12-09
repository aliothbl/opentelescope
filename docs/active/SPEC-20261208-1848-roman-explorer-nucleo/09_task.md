# Task 9.0: README, `remote` test and manual test script 1006 → DS9

> 2026-12-09 17:30: program 1004 → 1006 throughout (1004 has no public data; user 2026-12-09 17:08: "Use program 1006 (Recommended)").

<critical>Read prd.md and techspec.md in this folder; without that reading the task is invalid</critical>

## Overview

Finish the core for people arriving through the repository (README) and validate against the real MAST: a `remote` test that confirms the column names assumed in task 6.0, and a manual test script with a real program 1006 ID all the way to DS9. The manual test is run by @aliothbl.

<skills>
### Standard Skills Compliance

- `sdd-run-task` / `sdd-task-reviewer`.
</skills>

<requirements>
- FR-18: README with installation from git (uv and pip), short Python example, command list and astrometry accuracy (measured `WCSERRMX` value).
- FR-17: tests against the real MAST in the `remote` group, outside the default suite.
- Manual criterion in main.md: real program 1006 ID → `download → info → preview → to-fits` → DS9 with correct coordinates (evidence in `evidence/`).
</requirements>

## Subtasks

- [x] 9.1 `tests/remote/test_mast_live.py` (`@pytest.mark.remote`): `get_column_list()` written to `tests/data/roman_wfi_columns.json`; limited search `program=1006, level=L2`; download of 1 file → `open_image` → `to_fits`. (2026-12-09 17:31, commit `39f5366`)
- [x] 9.2 Run `uv run pytest -m remote` (with the user's authorization, since it accesses the network); fix `archive._COLUMNS` if it diverges and record the discovery in the journal. (2026-12-09 17:31, commit `39f5366`)
- [x] 9.3 README: what it is, installation, ~10-line example, command table, cache and `MAST_API_TOKEN`, astrometry accuracy, how to run the tests (default and `remote`), license. (2026-12-09 17:31, commit `39f5366`)
- [x] 9.4 `evidence/manual-test-script.md`: exact commands for the main flow (PRD, "User Experience") with room for the ID used, the `WCSERRMX` and the DS9 check (compare the RA/Dec of a star with Gaia/Aladin). (2026-12-09 17:31, commit `39f5366`)
- [x] 9.5 Update `docs/ARCHITECTURE.md` (region→feature map for `src/roman_explorer/`). (2026-12-09 17:31, commit `39f5366`)

## Implementation Details

See techspec.md: "Integration Tests", "E2E Tests" and "Known Risks" (unknown columns; little public data).

## Success Criteria

- `test -f README.md && grep -q "BSD 3-Clause" LICENSE` passes (README/LICENSE criterion in main.md).
- `uv run pytest -m "not remote"` passes without network (offline suite criterion in main.md).
- The `remote` test passes, or the absence of public L2 data for 1006 is recorded as a blocker in the journal for the user's decision.
- The manual criterion is ticked only by @aliothbl, with the evidence.

## Task Tests

- [x] Unit tests: not applicable (documentation) (2026-12-09 17:31, commit `39f5366`)
- [x] Integration tests (`tests/remote/test_mast_live.py`) (2026-12-09 17:31, commit `39f5366`)
- [ ] E2E (manual script run by the user) — pending @aliothbl (manual criterion in main.md)

<critical>ALWAYS CREATE AND RUN THE TASK TESTS BEFORE CONSIDERING IT DONE</critical>

## Relevant Files

- `README.md`, `tests/remote/test_mast_live.py`, `tests/data/roman_wfi_columns.json`
- `src/roman_explorer/archive.py` (`_COLUMNS`)
- `docs/active/SPEC-20261208-1848-roman-explorer-nucleo/evidence/manual-test-script.md`, `docs/ARCHITECTURE.md`
