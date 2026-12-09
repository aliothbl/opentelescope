# Task 2.0: `ids.py` — dataset ID parser

<critical>Read prd.md and techspec.md in this folder; without that reading the task is invalid</critical>

## Overview

Decompose Roman dataset IDs (e.g. `r0000101001001001001_0002_wfi01_f158`) into an immutable `DatasetId` and reject invalid IDs with a message that names the wrong component. Used by `archive` (per-dataset cache), `convert` (output name) and catalogs (grouping by filter).

<skills>
### Standard Skills Compliance

- `sdd-run-task` / `sdd-task-reviewer`.
</skills>

<requirements>
- FR-6: decompose into program, plan, pass, segment, observation, visit, exposure, detector and filter; reject invalid IDs pointing at the component.
- Plain-language messages, e.g. "program: expected 5 digits, got 8" (PRD, "Messages").
</requirements>

## Subtasks

- [x] 2.1 `DatasetId` (frozen dataclass) with the techspec fields, `raw`, `detector_num` and `group_key`; `__str__` returns the canonical ID. (2026-12-09 07:11, commit `2ce0b71`)
- [x] 2.2 `parse_id`: staged validation (prefix `r`, 19-digit numeric block, exposure, detector `wfi01`–`wfi18`, filter from the WFI list), accepting upper/lower case and surrounding whitespace; raises `InvalidDatasetId(component, expected, got)`. (2026-12-09 07:11, commit `2ce0b71`)
- [x] 2.3 Confirm the digit slicing with the intake ID (program `00001`, plan `01`, pass `001`, segment `001`, observation `001`, visit `001`, exposure `0002`, `wfi01`, `f158`) and document it in the docstring. (2026-12-09 07:11, commit `2ce0b71`)
- [x] 2.4 Tests `tests/test_ids.py`: valid ID decomposed; round-trip `str(parse_id(x)) == x`; parametrized table of invalid IDs (prefix, block length, exposure, `wfi00`, `wfi19`, filter `f999`, extra suffix) checking `component` and the message. (2026-12-09 07:11, commit `2ce0b71`)

## Implementation Details

See techspec.md, "Data Models" → `DatasetId`, and `errors.py` (task 1.0).

## Success Criteria

- `uv run pytest tests/test_ids.py` passes (`ids` criterion in main.md).
- mypy strict clean on `ids.py`.

## Task Tests

- [x] Unit tests (`test_ids.py`) (2026-12-09 07:11, commit `2ce0b71`)
- [x] Integration tests: `DatasetId` used as a dictionary key and sortable by `group_key` (2026-12-09 07:11, commit `2ce0b71`)
- [ ] E2E: not applicable

<critical>ALWAYS CREATE AND RUN THE TASK TESTS BEFORE CONSIDERING IT DONE</critical>

## Relevant Files

- `src/roman_explorer/ids.py`, `src/roman_explorer/errors.py`
- `tests/test_ids.py`
