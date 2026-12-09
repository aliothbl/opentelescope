# Bugs — roman-explorer core

> **File contract:** entries are APPEND-ONLY — never overwrite or delete existing bugs; only add new ones and update the **Status** field. Continuous IDs (BUG-01, BUG-02, … — always continue from the highest existing ID, across QA runs). On a QA re-run, every bug with status `Fixed` MUST be re-tested and set to `Verified` or `Reopened`.

## BUG-01

- **Affected requirement:** FR-15 (and FR-1: `search -o` saves the table)
- **Severity:** Low
- **Status:** Verified (QA round 2, 2026-12-09 19:48: folder created, 3 rows written)
- **Description:** `roman search -o PATH` fails when the parent folder of `PATH` does not exist, while `preview -o` and `to-fits -o` create it. The error is the raw OS message.
- **Reproduction steps:**
  1. `uv run roman search --program 1006 --filter F213 --level L2 --limit 3 -o docs/active/SPEC-20261208-1848-roman-explorer-nucleo/tmp/qa/found.ecsv` with `tmp/qa/` missing.
- **Expected:** the folder is created (as in `preview`/`to-fits`) and the table is written.
- **Observed:** `error: [Errno 2] No such file or directory: '/home/.../tmp/qa/found.ecsv'`, exit 1; the MAST query result is not saved.
- **Evidence:** evidence/qa/qa-run.md (section "BUG-01")
- **Fix applied:** `cli.search` creates `output.parent` (`mkdir(parents=True, exist_ok=True)`) before writing the table, like `preview`/`to-fits` (commit `771fe5e`)
- **Regression tests:** `tests/test_cli.py::TestReviewFixes::test_search_output_creates_missing_folders` (fails without the fix with the QA error)

## BUG-02

- **Affected requirement:** FR-14
- **Severity:** High
- **Status:** Verified (QA round 2, 2026-12-09 19:48: same real file, 512 px → 0.0027% transparent, was 22.8%; evidence/qa/BUG-02-fixed-512-on-white.png)
- **Description:** on real data the reduced PNG has large transparent areas: `save_png` makes a whole reduction block transparent when **any** of its pixels is bad. Real L2 files have ~0.8% `DO_NOT_USE` pixels spread over the detector, so 7% of the PNG is transparent at `--size 1024` and 23% at `--size 512` (about 3% at the default 2048). Over a light background (chat, web page, slide) the image looks riddled with holes. The synthetic fixtures have only a few bad pixels, so the offline tests never showed it.
- **Reproduction steps:**
  1. `uv run roman download r0100601001001001001_0001_wfi01_f213` (program 1006, public).
  2. `uv run roman preview <file>_cal.asdf -o p.png --size 512`.
  3. Open `p.png` over a white background.
- **Expected:** bad pixels are transparent (FR-14) without wiping out the valid pixels around them: a reduced pixel is the mean of the valid pixels of its block, and is transparent only when its block has no valid pixel (or too few).
- **Observed:** 22.8% of the 511×511 PNG is transparent; the field shows as noise-like speckle over white.
- **Evidence:** evidence/qa/BUG-02-preview-512.png, evidence/qa/BUG-02-preview-512-on-white.png
- **Fix applied:** new `viz._reduce`: each reduced pixel = sum of the valid pixels of its block / their count; the block is bad (transparent) only when the count is 0. Also removes the darkening of blocks by bad pixels averaged in as 0 (commit `771fe5e`)
- **Regression tests:** `tests/test_viz.py::TestSavePng::test_reduced_block_is_the_mean_of_its_valid_pixels`, `::test_real_like_bad_pixel_density_keeps_the_png_opaque` (1% scattered bad pixels + one all-bad block → exactly 1 transparent pixel), `::test_reduced` updated (no transparent block at factor > 1 for isolated bad pixels). Mutation (old `np.any` rule) → 6 failures, 31/64 blocks transparent
