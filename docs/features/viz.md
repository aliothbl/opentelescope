# Feature: viz

**Keywords:** preview, png, stretch, asinh, percentile, ImageNormalize, wcsaxes, colorbar, block_reduce, transparency, dq
**Main files:**
  - src/opentelescope/viz.py
  - tests/test_viz.py
**Summary:** Renders a `TelescopeImage` as a matplotlib figure with RA/Dec axes and colorbar (`preview`) or as a reduced, axis-free RGBA PNG with transparent bad pixels for sharing (`save_png`).

## Specs for this feature
### Completed
- SPEC-20261208-1848-roman-explorer-nucleo | 2026-12-09 | `12c2cef` | roman-explorer core
- SPEC-20261210-1713-output-polish | 2026-12-10 | `1782431` | output polish: plurals, one line per download, matplotlib with_extremes
- SPEC-20261218-1652-rename-opentelescope | 2026-12-18 | `67fe34c` | follows `TelescopeImage` (names only)
### Planned (future/)
- (none in `future/` on this branch; a color-composite module is a phase-2 draft on branch `docs/phase2-specs`)

## Current state
Normalization: `ImageNormalize(interval=AsymmetricPercentileInterval(pmin, pmax), stretch=asinh|linear|log|sqrt)` computed over valid pixels only (valid = not `dq & bad_bits`, finite, not masked); defaults asinh, (0.5, 99.5), cmap gray, `bad_bits=DO_NOT_USE`.

`viz.preview(image, *, ax=None, stretch, percentiles, cmap, bad_bits, bad_color="cyan")` → Figure: with a WCS, `projection=image.wcs` gives RA/Dec axes (gwcs APE 14); colorbar labelled with the unit; bad pixels drawn in `bad_color` (outside the colormap) and named in a legend; without a WCS or with all pixels bad → pixel axes + `NoWcsWarning`/`NoValidPixelsWarning`. Works with an external `ax`, also inside a SubFigure.

`viz.save_png(image, path, *, size=2048, stretch, percentiles, cmap, bad_bits)` → reduces by `factor = ceil(max(shape)/size)` with `_reduce`: each reduced pixel is the mean of the VALID pixels of its block, transparent (alpha 0) only when the block has no valid pixel; at factor 1 exactly the bad pixels are transparent. Writes RGBA with `imsave(origin="lower")`, creating the folder. Real L2 (0.8% bad pixels): 0.003% transparent at 512 px, 0.12% at 2048; real L3: transparent exactly where the skycell has no coverage. Backend Agg.

## Active architectural decisions
- DEC-20261209-1125-bad-color-outside-colormap [active] (SPEC-20261208-1848-roman-explorer-nucleo) — bad pixels in the axes preview use a color outside the colormap plus a legend, so they are not mistaken for data and color is not the only cue.
- DEC-20261209-1945-valid-only-block-mean [active] (SPEC-20261208-1848-roman-explorer-nucleo) — the reduced PNG averages only valid pixels per block and blanks a block only when it has none (BUG-02). Trade-off: a block with one valid pixel shows that pixel's value.

## Alternatives considered and rejected
- SPEC-20261208-1848-roman-explorer-nucleo | block transparent if ANY of its pixels is bad (bad pixels averaged in as 0) — rejected at 2026-12-09 19:45 (BUG-02). On real L2 data it blanked 7–23% of the PNG.

## Gotchas
- SPEC-20261208-1848-roman-explorer-nucleo | synthetic fixtures have only isolated bad pixels (2026-12-09 19:45) — any reduction over a quality mask must be tested with a real-like bad-pixel density (~1% scattered), not only isolated pixels.
- SPEC-20261208-1848-roman-explorer-nucleo | with log/sqrt stretch, values below the lower percentile take the colormap's lowest color, not `bad_color` (2026-12-09 19:57) — only flagged/non-finite pixels are "bad".
- SPEC-20261210-1713-output-polish | matplotlib 3.11 marks `Colormap.set_bad` PendingDeprecation (2026-12-10 17:17) — use `cmap.with_extremes(bad=...)` (returns a copy); the default bad color is transparent black, so `with_extremes(bad=(0, 0, 0, 0))` equals `set_bad(alpha=0.0)` (PNGs checked pixel-identical).
