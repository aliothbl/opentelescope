# Task 5.0: `viz.py` — preview and PNG

<critical>Read prd.md and techspec.md in this folder; without that reading the task is invalid</critical>

## Overview

Generate a good-contrast preview with RA/Dec axes when a WCS is present, and a reduced PNG, without axes, with bad pixels transparent, for sharing.

<skills>
### Standard Skills Compliance

- `sdd-run-task` / `sdd-task-reviewer`.
- `dataviz` (user skill): load before writing the figure code (colormap, axis labels).
</skills>

<requirements>
- FR-13: configurable stretch (default asinh, percentiles 0.5–99.5) and celestial axes when a WCS is present; warning and pixel axes when there is no WCS or when all pixels are bad.
- FR-14: PNG without axes, configurable maximum `size` (default 2048), alpha 0 on bad pixels (`DO_NOT_USE` by default) and non-finite ones.
- PRD, Accessibility: grayscale default colormap; alternatives configurable.
</requirements>

## Subtasks

- [x] 5.1 `_normalize(data, mask, stretch, percentiles)`: `ImageNormalize` over the valid pixels; stretches `asinh|linear|log|sqrt`; an invalid value raises `ValueError` with the accepted list. (2026-12-09 11:27, commit `f493cc3`)
- [x] 5.2 `preview`: figure with `projection=image.wcs` when a WCS is present, labels "RA"/"Dec", colorbar with the unit; `Agg` backend; accepts an external `ax`. (2026-12-09 11:27, commit `f493cc3`)
- [x] 5.3 `save_png`: `block_reduce`, normalization, RGBA with alpha and `imsave`; returns the `Path`. (2026-12-09 11:27, commit `f493cc3`)
- [x] 5.4 Tests `tests/test_viz.py`: `WCSAxes` axes with WCS; fallback with warning (`pytest.warns`/`caplog`) for no WCS and all bad; PNG read back with `max(shape) <= size`, alpha 0 exactly on the `DO_NOT_USE` pixels (at reduced scale: the block with at least one bad pixel) and 255 elsewhere; invalid stretch. (2026-12-09 11:27, commit `f493cc3`)

## Implementation Details

See techspec.md: "Integration Points" → Visualization, and "Main Interfaces" (`preview`, `save_png`).

## Success Criteria

- `uv run pytest tests/test_viz.py` passes (`viz` criterion in main.md).
- Tests open no window (`Agg` backend) and close the figures (`plt.close`).

## Task Tests

- [x] Unit tests (`test_viz.py`) (2026-12-09 11:27, commit `f493cc3`)
- [x] Integration tests: L2 fixture → `open_image` → `save_png` → valid PNG read back with matplotlib (2026-12-09 11:27, commit `f493cc3`)
- [ ] E2E: visual inspection in the manual test (task 9.0)

<critical>ALWAYS CREATE AND RUN THE TASK TESTS BEFORE CONSIDERING IT DONE</critical>

## Relevant Files

- `src/roman_explorer/viz.py`, `src/roman_explorer/io.py`
- `tests/test_viz.py`
