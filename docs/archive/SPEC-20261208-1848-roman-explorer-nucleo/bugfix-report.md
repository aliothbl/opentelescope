# Bugfix Report - roman-explorer core

Date: 2026-12-09 19:45 · after QA round 1 · fix commit `771fe5e`

## Summary
- Total bugs: 2
- Bugs fixed: 2
- Regression tests created: 3 (plus 1 updated)

## Details per Bug
| ID | Severity | Status | Fix | Tests created |
|----|----------|--------|-----|---------------|
| BUG-02 | High | Fixed | Root cause: `save_png` reduced the bad mask with `np.any` (one bad pixel blanks its block) and averaged bad pixels in as 0. New `viz._reduce`: mean of the valid pixels of each block; transparent only when the block has no valid pixel. | `test_reduced_block_is_the_mean_of_its_valid_pixels`, `test_real_like_bad_pixel_density_keeps_the_png_opaque`; `test_reduced` updated |
| BUG-01 | Low | Fixed | Root cause: `cli.search` wrote the table without creating its folder. Now `output.parent.mkdir(parents=True, exist_ok=True)` first, like `preview`/`to-fits`. | `test_search_output_creates_missing_folders` |

Mutation checks: restoring the old `np.any` rule makes 6 viz tests fail (31/64 blocks
transparent in the real-like-density test); removing the `mkdir` makes the CLI test fail with
the error QA saw.

## Tests
- Unit tests: ALL PASSING (`uv run pytest`: 342 passed, 3 deselected)
- Integration tests: ALL PASSING (CLI tests in the same run; remote tests unchanged)
- E2E tests: re-checked on real data in QA round 2
- Type check: NO ERRORS (`uv run mypy src`); ruff check and format clean
