# Task 3.0: `io.py` + synthetic ASDF fixtures

<critical>Read prd.md and techspec.md in this folder; without that reading the task is invalid</critical>

## Overview

Open Roman L2 and L3 files and deliver a `RomanImage` with image, uncertainty, quality, WCS, metadata and physical unit. L1 has metadata only. This is the base for `viz`, `convert` and the catalogs. Includes the synthetic fixtures that tasks 4.0, 5.0 and 8.0 reuse.

<skills>
### Standard Skills Compliance

- `sdd-run-task` / `sdd-task-reviewer`.
- `roman_datamodels` 0.22 API confirmed in the techspec (`maker_utils.mk_level2_image`/`mk_level3_mosaic`/`mk_level1_science_raw`, `dqflags.pixel.DO_NOT_USE`, `meta.wcs`).
</skills>

<requirements>
- FR-7: L2 (`ImageModel`) and L3 (`MosaicModel`) with data/err/dq/wcs/meta and recorded unit.
- FR-8: L1 metadata only; asking for the image of an L1 raises `UnsupportedLevel` with an explanatory message.
- FR-9: mask on demand (`apply_dq`, default `bad_bits = DO_NOT_USE`, user decision 2026-12-08 19:22).
- FR-10: `summary` with level, filter, detector, exposure time, center and dimensions.
</requirements>

## Subtasks

- [x] 3.1 Fixtures in `tests/conftest.py` (`session` scope): `l2_path`, `l2_dn_path` (incomplete flux, for DN/s), `l3_path`, `l1_path`, `l2_nowcs_path`, with Gaussian-over-noise data and `DO_NOT_USE` pixels at known positions, generated in `tmp_path_factory` with a small shape (64×64). (2026-12-09 08:14, commit `664058c`)
- [x] 3.2 `RomanImage` and `ImageSummary` (dataclasses) per the techspec. (2026-12-09 08:14, commit `664058c`)
- [x] 3.3 `open_image`: identifies the model, copies the arrays before closing the file, `_infer_unit` (L2 via `cal_step.flux`, L3 = MJy/sr) and `apply_dq` with `MaskedArray`. (2026-12-09 08:14, commit `664058c`)
- [x] 3.4 `read_meta` for L1/L2/L3 (serializable dict) and `UnsupportedLevel` on `open_image(L1)`. (2026-12-09 08:14, commit `664058c`)
- [x] 3.5 `summary`: center from the WCS at the central pixel, falling back to `wcsinfo.ra_ref/dec_ref`; `__str__` as a text table. (2026-12-09 08:14, commit `664058c`)
- [x] 3.6 Tests `tests/test_io.py` covering each FR above, including unit in both cases, mask only on the requested bits (another flag is not masked by default, is masked with custom `bad_bits`) and a missing/non-ASDF file raising a readable error. (2026-12-09 08:14, commit `664058c`)

## Implementation Details

See techspec.md: "Data Models" (`RomanImage`, Unit, `ImageSummary`), "Integration Points" → Roman format, and "Unit Tests" → conftest.

## Success Criteria

- `uv run pytest tests/test_io.py` passes (`io` criterion in main.md).
- No file stays open after `open_image` (check with `ResourceWarning` as error in the test).
- mypy strict clean.

## Task Tests

- [x] Unit tests (`test_io.py`) (2026-12-09 08:14, commit `664058c`)
- [x] Integration tests: fixture written to disk → `open_image` → `summary` consistent with the WCS (2026-12-09 08:14, commit `664058c`)
- [ ] E2E: not applicable

<critical>ALWAYS CREATE AND RUN THE TASK TESTS BEFORE CONSIDERING IT DONE</critical>

## Relevant Files

- `src/roman_explorer/io.py`, `src/roman_explorer/errors.py`
- `tests/conftest.py`, `tests/test_io.py`
