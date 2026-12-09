# Review: Task 05 - `viz.py` — preview and PNG

**Reviewer:** AI Code Reviewer
**Date:** 2026-12-09
**Task file:** 05_task.md
**Review cycle:** 1/3
**Status:** APPROVED WITH OBSERVATIONS

## Summary

This cycle reviews the uncommitted work on top of `0adf338`. It adds the new `src/roman_explorer/viz.py` (`preview`, `save_png`, `_normalize`, `_bad_mask`) and the new `tests/test_viz.py` (34 tests), and adds `NoValidPixelsWarning` to `src/roman_explorer/errors.py`.

The implementation covers FR-13, FR-14 and the PRD accessibility rule (grayscale by default, other colormaps configurable):

- Contrast uses an `ImageNormalize` with an asymmetric percentile interval, computed over the valid pixels only.
- With a WCS the axes are `WCSAxes` labeled "RA"/"Dec". With no WCS, or when every pixel is bad, the axes are in pixels and a warning is emitted.
- The colorbar is labeled with the unit.
- `save_png` reduces by block mean with the factor `ceil(max(shape)/size)`. Alpha is 0 exactly on bad and non-finite pixels, and on any block that contains one.
- An invalid stretch, cmap, percentiles, bad_color or size raises `ValueError` before any file is written.

Results: `uv run pytest` gives **181 passed**. The 534 warnings are all third-party (gwcs `AstropyDeprecationWarning`, and numpy/astropy `RuntimeWarning` from the WCSAxes tick formatter). `uv run mypy src` is clean (strict, 9 files). `ruff check` and `ruff format --check` are clean (19 files).

### Judgment of the journal decisions (LOG 2026-12-09 11:15)

| Decision | Judgment |
|---|---|
| `Figure` without `pyplot` (no window, no global state, no `plt.close`) | ✅ Sound. It meets the intent of the success criterion ("open no window, close the figures") more strongly than `Agg` + `plt.close`: no figure is registered in pyplot, so none can leak. `Figure.savefig` still works for the CLI (task 7). |
| `block_reduce(func=np.mean)`, bad mask with `np.any`, partial edge blocks dropped | ✅ Sound. The trimming is documented in the docstring and is what keeps `max(shape) <= size`. Bad pixels are zeroed before the mean, so NaN cannot spread into neighbouring blocks. Blocks with a bad pixel are transparent anyway. |
| `ImageNormalize(clip=False)` because `clip=True` drops the mask | ✅ Confirmed independently on astropy 8.0.3: with `clip=True`, a masked value comes back as an unmasked `1.0`. A mutation in a scratch copy (`clip=False` → `clip=True`) makes 2 tests fail (`test_bad_pixels_use_bad_color_not_a_colormap_color`, `test_custom_bad_color`), so the regression is guarded. I also checked that with `clip=False` the `sqrt`/`log` stretches do not produce NaN below `vmin` (astropy 8 maps it to negative values that the colormap clamps), so no valid pixel can come out in `bad_color`. |
| **Deviation:** cyan `bad_color` plus a legend in the preview; `save_png` stays alpha 0 | ✅ Accepted. This is not a contract break. FR-13, the `viz` criterion in main.md ("`save_png` ... bad dq transparent") and task 5.0 ("PNG ... bad pixels transparent") require transparency only for the PNG (FR-14), and no requirement says how the preview draws bad pixels. Transparent over a white background would look like the brightest pixels, which is misleading. A color outside the map, named in a legend, is the right choice (see `tmp/render/preview_l2.png` and `preview_l3.png`: the cyan reads clearly on gray and on magma). The new `bad_bits`/`bad_color` parameters are additive keyword-only arguments. See M2: the techspec still has to be synced. |
| Colorbar ticks evenly spaced in normalized space | ✅ Good. Under asinh, ticks placed in data space overlap. Pinned by `test_colorbar_ticks_evenly_spaced_on_the_bar`. |

## Files Reviewed

| File | Status | Findings |
|------|--------|----------|
| `src/roman_explorer/viz.py` | ⚠️ Issues | 1 Medium, 2 Low |
| `tests/test_viz.py` | ⚠️ Issues | 2 Low |
| `src/roman_explorer/errors.py` | ✅ OK | 0 |
| `docs/active/SPEC-20261208-1848-roman-explorer-nucleo/techspec.md` (not changed) | ⚠️ Issues | 1 Medium |

## Findings

### 🔴 Critical

No critical findings.

### 🟠 High

No high findings.

### 🟡 Medium

**M1 — `preview(ax=...)` fails with a bare `AssertionError` when `ax` belongs to a `SubFigure`** (`src/roman_explorer/viz.py:117-119`)

The function supports an external `ax`, but `ax.get_figure()` returns the `SubFigure` when the axes are in a subfigure, which is a normal matplotlib layout. In that case the `assert isinstance(parent, Figure)` fails with no message. I reproduced this with `fig.subfigures(1, 2)[0].add_subplot(projection=image.wcs)`. Also, under `python -O` the assert is stripped and the narrowing is lost.

Fix: climb to the root figure in a way that also works with the declared floor `matplotlib>=3.8` (`get_figure(root=True)` only exists from 3.10):

```python
from matplotlib.figure import Figure, SubFigure

parent = ax.get_figure()
while isinstance(parent, SubFigure):
    parent = parent.get_figure()
if not isinstance(parent, Figure):
    raise ValueError("ax is not attached to a figure")
fig = parent
```

`fig.colorbar(shown, ax=ax)` works with axes inside a subfigure. Add a test with `Figure().subfigures(1, 2)`.

**M2 — The techspec "Main Interfaces" section is out of sync with the public `preview` signature** (`techspec.md:59-60`, `techspec.md:115`)

`preview` now takes `bad_bits: int = DO_NOT_USE` and `bad_color: str = BAD_COLOR`. The module also exports `BAD_COLOR`/`STRETCHES` and adds `NoValidPixelsWarning`. The "Visualization" integration point does not mention that the preview draws bad pixels in `bad_color` with a legend. Task 4.0 synced the techspec for its own decisions, so the same should be done here. Task 7.0 (CLI) reads this section. Also record that `roman preview --axes` (which goes through `preview` + `savefig`) will show bad pixels in cyan rather than transparent. Only `--no-axes` (`save_png`) gives transparency, which is consistent with FR-14.

### 🟢 Low

**L1 — Unused fixture `l2_nowcs_path`** (`tests/test_viz.py:71`). `test_bad_pixel_legend` requests it but never uses it. Remove it from the signature.

**L2 — `save_png` with an extreme aspect ratio emits a misleading warning and then raises a raw numpy error** (`src/roman_explorer/viz.py:172-192`). When the shorter side is smaller than `factor` (probe: shape `(3, 5000)`, `size=100` → `factor=50`), `block_reduce` returns an array with 0 rows. Then `NoValidPixelsWarning` ("every pixel is flagged bad") fires, which is false, and `imsave` raises `ValueError: zero-size array to reduction operation maximum`. This does not happen with real WFI images (4088²) or mosaics. A cheap guard:

```python
if min(image.shape) // factor == 0:
    raise ValueError(f"size={size} reduces {image.shape} to an empty image")
```

**L3 — `save_png` makes a float64 copy** (`src/roman_explorer/viz.py:170`). `np.where(bad, 0.0, np.asarray(image.data, dtype=np.float64))` doubles the memory of a large L3 mosaic, which is the risk accepted in the techspec, while `preview` uses float32. `np.where(bad, np.float32(0), np.asarray(image.data, dtype=np.float32))` halves the peak with no visible loss (8-bit PNG output).

**L4 — Import inside a test** (`tests/test_viz.py:208`). `L3_NAN_PIXEL` and `L3_NO_COVERAGE_PIXELS` are imported inside `test_l3_derived_dq`, while the other conftest constants are imported at line 17. Move them to the module-level import.

## ✅ Positive Highlights

- Rendering bugs were found by looking at real output (`tmp/render/`), not only through asserts. The `clip=True` problem would have gone unnoticed, and the tests now guard it (confirmed by mutation).
- Exact alpha tests at full size and at reduced size, with factors that do and do not divide the shape (`size` 16, 20, 32, 63, 64), on a non-square image, with NaN/Inf, with custom `bad_bits` and with the derived L3 `dq`. This goes beyond "alpha 0 on bad pixels" and pins "255 elsewhere".
- All validation happens before any side effect. `TestInvalidOptions` asserts that no file was created, and every error message lists the accepted values.
- The legend appears only when there are bad pixels (`test_bad_pixel_legend` checks both cases). The colorbar uses `%.3g` and evenly spaced ticks. The default `gray` is pinned by a test.
- `_bad_mask` combines `dq & bad_bits`, non-finite values and an existing mask (`apply_dq=True`), so `preview`/`save_png` behave the same whether or not the image was opened with the mask.
- `NoValidPixelsWarning` follows the existing `RomanExplorerWarning` hierarchy, with a short docstring in the same style as `NoWcsWarning`.

## Standards Compliance

Standards source: CLAUDE.md (public repo, code and docs in English), `docs/CONSTITUTION.md`, `[tool.ruff]`/`[tool.mypy]` in `pyproject.toml`, the style of `io.py`/`convert.py`; the `dataviz` skill as required by the task.

| Standard | Status |
|----------|--------|
| Project code conventions (docstrings with Args/Raises/Warns, `__all__`, project warnings) | ✅ |
| Lint / format (`ruff check`, `ruff format --check`) | ✅ |
| Typing (`mypy` strict) | ✅ (the `assert` used for narrowing is M1) |
| Project language/runtime (Python 3.11+, English) | ✅ |
| Dataviz / accessibility (gray by default, colormap outside the map for bad pixels, axis and unit labels) | ✅ |
| Contract (FR-13, FR-14, main.md `viz` criterion) | ✅ |
| Techspec synced with the public interface | ⚠️ (M2) |
| Tests (`tests/test_viz.py`, integration fixture → `open_image` → `save_png` → read back) | ✅ |

## Recommendations

1. Fix M1 (climb to the root figure, `ValueError` instead of `assert`) and add the subfigure test.
2. Sync `techspec.md` (M2): the `preview` signature with `bad_bits`/`bad_color`, `NoValidPixelsWarning`, and how the preview draws bad pixels, plus the note for the CLI `--axes` case.
3. Optional: L1–L4 (unused fixture, empty-output guard, float32 in `save_png`, import at the top).

## Verdict

**APPROVED WITH OBSERVATIONS.** There are no Critical or High findings. The suite, mypy and ruff are green, and the `viz` criterion (`uv run pytest tests/test_viz.py`) is met. The preview deviation (cyan plus a legend) is justified and stays inside the contract, because transparency is required only for the PNG. The two Medium findings (subfigure axes and techspec sync) can be fixed in this task before the commit, or recorded as an observation. Neither blocks closing task 5.0.
