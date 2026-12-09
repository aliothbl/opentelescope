# Review: Task 09 - README, `remote` test and manual test script

**Reviewer:** AI Code Reviewer
**Date:** 2026-12-09
**Task file:** 09_task.md
**Review cycle:** 2/3
**Status:** APPROVED WITH OBSERVATIONS

## Summary

Cycle 2 reviews everything task 9.0 now delivers, all of it uncommitted on top of `632a357`:

- The original task-9.0 files: `README.md`, `tests/remote/`, `tests/data/roman_wfi_columns.json`,
  `evidence/manual-test-script.md` and `docs/ARCHITECTURE.md`.
- The fixes from the remote run (task 9.2, journal 16:48/17:08). `archive.py` now uses the real
  `roman_wfi` columns (`optical_element`, `productLevel` with digit values) and downloads one
  science file per dataset, selected by `file_suffix`. It also accepts L3 skycell IDs. `cli.py`
  gains `download --level`. `fakes.py`, `test_archive.py` and `test_cli.py` were updated to match.
- The Roman stack upgrade the user approved (journal 17:08: "Upgrade now, inside this SPEC
  (Recommended)"). The pins move to rdm 1.2 / asdf ≥4.1 / gwcs 1.0, and `uv.lock` was re-resolved.
  `io.py`/`convert.py` read the rdm 1.2 L3 metadata, the conftest fixtures use `create_fake_data`,
  and techspec.md has a new deviation block.

Every cycle-1 finding has been fixed and checked (table below). The offline suite is green
(338 passed, 3 deselected), and so are mypy and ruff. The user-authorized remote run passed
(journal 17:25: 3 passed, WCSERRMX = 0.0056854″). This review only collected the remote tests and
did not run them. The new download selection is correct against the real product-list shape
recorded at 16:48 and has good test coverage. Only Low observations remain.

### Cycle-1 findings: status

| ID | Status | Where verified |
|---|---|---|
| C-1 offline suite red | ✅ Fixed | `uv run pytest` → 338 passed, 3 deselected, 0 failed/errors |
| H-1 README 1004/F158, outdated download text | ✅ Fixed | README.md:51 (`program=1006, filter="F213"`), :14-19 (one science file per level), :69 (`--level`), :101-103 (1006 WCSERRMX) |
| H-2 manual script 1004 / old criterion | ✅ Fixed | manual-test-script.md:1-6 quotes main.md:87 verbatim; :32 searches program 1006 |
| M-1 commands not runnable / relative `evidence/` | ✅ Fixed | manual-test-script.md:11-24 (`uv run`, `$SPEC/$EV/$TMP` from the repo root, `mkdir -p "$TMP"`) |
| M-2 `get_column_list` without timeout | ✅ Fixed | test_mast_live.py:68-70 (`_socket_timeout`) |
| M-3 wrong filter value skipped silently | ✅ Fixed | test_mast_live.py:54-63 (unfiltered probe fails instead of skipping) |
| L-1 `--overwrite` on `search -o` | ✅ Fixed | README.md:68 |
| L-2 hard-coded cache path in the example | ✅ Fixed | README.md:52 ("into the cache (see below)") |
| L-3 unquoted `[SCI]` glob | ✅ Fixed | manual-test-script.md:91 |
| L-4 large FITS in `evidence/` | ✅ Fixed | manual-test-script.md:76 (`$TMP/field.fits`; `docs/active/**/tmp/` is gitignored) |
| L-5 bare `KeyError` on WCSERRMX; `dataset` excluded from the name check | ✅ Fixed | test_mast_live.py:97; :75 now checks every `_COLUMNS` entry |
| L-6 ARCHITECTURE `tests/data/`, download note | ✅ Fixed | ARCHITECTURE.md:11, :20 |

## Files Reviewed

| File | Status | Findings |
|------|--------|----------|
| README.md | ✅ OK | 0 |
| docs/ARCHITECTURE.md | ✅ OK | 0 |
| docs/active/.../evidence/manual-test-script.md | ✅ OK | 0 |
| docs/active/.../techspec.md (deviation block) | ✅ OK | 0 |
| docs/active/.../main.md (criterion 1004 → 1006, with user quote) | ✅ OK | 0 |
| docs/active/.../09_task.md, tasks.md | ⚠️ Issues | L-4 |
| pyproject.toml / uv.lock | ⚠️ Issues | L-1 |
| src/roman_explorer/archive.py | ⚠️ Issues | L-3 |
| src/roman_explorer/cli.py | ✅ OK | 0 |
| src/roman_explorer/io.py | ✅ OK | 0 |
| src/roman_explorer/convert.py | ⚠️ Issues | L-2 |
| tests/remote/test_mast_live.py, tests/remote/__init__.py | ⚠️ Issues | L-5 |
| tests/data/roman_wfi_columns.json | ✅ OK | 0 |
| tests/conftest.py, tests/fakes.py | ✅ OK | 0 |
| tests/test_archive.py, test_cli.py, test_convert.py, test_io.py | ✅ OK | 0 |

## Findings

### 🔴 Critical

No critical findings.

### 🟠 High

No high findings.

### 🟡 Medium

No medium findings.

### 🟢 Low

- **L-1 `pyproject.toml:20-21`: `asdf` and `asdf-astropy` have no upper bound.** The comment at
  :17-18 says "Minor-version bounds on the Roman libs", and rdm/gwcs are bounded. asdf is not, and
  rdm 1.2 does not bound it either (`Requires: asdf, asdf-astropy, ...`). asdf majors have broken
  the Roman stack before (the old `asdf<4` pin). A fresh `pip install` from git would pick up a
  future asdf 7. Consider `asdf>=4.1,<7` (the lock has 6.0.0), or say in the comment that asdf is
  left open on purpose.

- **L-2 `src/roman_explorer/convert.py:218`: `DATE-OBS` depends on the `Time` object's format.**
  `meta_text(coadd_info.get("time_first"))` is `str(Time)`, which follows the stored `format`.
  The rdm 1.2 fake data (and very likely real files) use `isot`, so the value is valid FITS
  today. The old L3 path converted explicitly with `Time(mjd, format="mjd").isot`. The L2 path
  (`exposure.start_time`, :222) has the same pre-existing pattern. A small helper keeps both
  paths format-independent:

  ```python
  def _iso(value: Any) -> str | None:
      if isinstance(value, Time):
          return str(value.utc.isot)
      return meta_text(value)
  ```

- **L-3 `src/roman_explorer/archive.py:462-468`: a skycell ID with a bad filter gets an
  exposure-ID error message.** `_canonical_id("r00001_p_v01001001001001_082m68x57y29_f999")`
  raises `invalid dataset ID ...: visit_id: expected 19 digits ... got '5 characters: 00001'`.
  The exception class is right, but the message misleads: the input is a skycell ID with an
  unknown filter. Suggested fix: when `_SKYCELL_ID` matches but the filter is not in
  `WFI_FILTERS`, raise `InvalidDatasetId(f"invalid dataset ID {text!r}: unknown filter
  {match.group('filter')!r}")`.

- **L-4 `09_task.md:1,7,18,23` and `tasks.md:15` still say program 1004.** main.md:87, the README
  and the manual script follow the 17:08 decision. The task title, the overview, the requirement
  line and subtask 9.1 do not. The deviation is in techspec.md and the journal, so this is only
  consistency. When 9.0 is ticked, a short "(→ 1006 per user 17:08)" note in 09_task.md/tasks.md
  would avoid confusion at QA/feature review.

- **L-5 `tests/remote/test_mast_live.py:55,67`: `archive._client(settings)` is built outside
  `_socket_timeout`.** `archive.download` builds the client inside it (`_with_retry(lambda:
  _client(settings))` under `_socket_timeout`). If building `MastMissions` touches the network,
  a stalled MAST could block here with no timeout. The risk is small, since the run passed in
  4:31. Moving `_client(...)` inside the existing `with` blocks makes the remote test consistent
  with production code.

## ✅ Positive Highlights

- **Download selection matches the real product list.** It picks the science file by
  `file_suffix` and falls back to the file name (`_suffix`). It drops the ~15 CRDS reference
  files (up to 738 MB each), segmentation maps, catalogs and previews. A missing science file is
  a clear `MastQueryError("... no L2 product (_cal.asdf) ...")`. The fake product list now has
  the same shape as MAST's (`_segm.asdf`, `_cat.parquet`, preview, reference file with an empty
  suffix), so `test_only_the_science_file` would catch a regression to "every ASDF".
- **The level resolution order is well thought out and fully tested.** The order is: explicit
  `level` → the level the table was searched with (from table meta, which survives slicing and
  ECSV) → a single-level `productLevel` value → the ID kind. `_level_from_column` correctly
  treats a level list (`"1, 2"`, `"3, 4"`) as "no preference". Each branch has its own test
  (`test_level_from_the_search_table`, `test_level_list_in_column_uses_the_default`,
  `test_level_the_table_was_searched_with`, `test_explicit_level`, `test_unknown_level`,
  `test_l3_skycell_id`, `test_suffix_read_from_name_without_file_suffix_column`, and the CLI's
  `test_download_level`).
- **The stack upgrade was done carefully.** The fixtures keep the schema dtypes (L2 `err`
  float16). They build `cal_step` from the schema's own required list instead of hard-coding step
  names. The removed `AssociationsModel` case is replaced by a stub that still exercises the
  "no metadata" branch. The L3 metadata paths were checked against rdm 1.2
  (`instrument.optical_element`, `observation.program`, `coadd_info.exposure_time/time_first`),
  and the old 0.22 paths are gone from `src/` (grep: no `meta.basic`, `product_exposure_time`,
  `maker_utils`, `opt_elem`, `product_level` or `filter_products` left).
- **The remote test now fails on a value mismatch instead of skipping.** The unfiltered probe
  produces a precise error message (names `_LEVEL_VALUES` and the column), which is exactly the
  failure mode that hit at 16:48.
- **The documentation matches the measured results.** The README's astrometry section names the
  real exposure and the measured 0.0057″ (≈5% of a 0.11″ pixel). The manual script quotes the
  current main.md criterion verbatim and records the 1004 → 1006 change with its date.
- **The process trail is complete.** techspec.md has a "Deviations found in task 9.0" block with
  the user's literal quotes (R.6.2). main.md:87 records the criterion change with the quote.
  The journal has 16:48/17:08/17:25 entries.

## Standards Compliance

Standards source: CLAUDE.md, docs/RULES.md, docs/CONSTITUTION.md, `[tool.ruff]`/`[tool.mypy]`/`[tool.pytest]` in pyproject.toml

| Standard | Status |
|----------|--------|
| Project code conventions | ✅ |
| Lint / format (`uv run ruff check .`, `uv run ruff format --check .`) | ✅ (All checks passed; 25 files already formatted) |
| Typecheck (`uv run mypy src`) | ✅ (no issues in 10 source files) |
| Project language/runtime (Python 3.11+, English in a public repo) | ✅ |
| Dependency pins / lock | ⚠️ L-1 (asdf has no upper bound) |
| Temp files in SPEC `tmp/` / `evidence/` (R.12, ban 4) | ✅ (manual script uses `$TMP`/`$EV`; no stray `./evidence` or `./tmp` at the root) |
| No secrets in docs (R.15) | ✅ (token only as `MAST_API_TOKEN=...`, with "never paste it here") |
| R.6.2: scope/criterion change authorized by the user | ✅ (main.md:87 and techspec quote the 17:08 answers) |
| Tests (`uv run pytest`) | ✅ (338 passed, 3 deselected, 0 failed; 73 warnings, all third-party or the pre-existing `set_bad` PendingDeprecation in viz) |
| Remote tests excluded from the default suite (FR-17) | ✅ (`uv run pytest -m remote --collect-only -q` → 3/341 collected; not run here) |
| README criterion verify (`grep BSD 3-Clause LICENSE && grep ^## Install && grep "roman to-fits"`) | ✅ |

## Recommendations

1. (Optional, before commit) Cap asdf at the tested major (L-1).
2. (Optional) Make `DATE-OBS` format-independent with an explicit `.isot` (L-2), and give
   skycell IDs with a bad filter their own error message (L-3).
3. When ticking 9.0, add the 1004 → 1006 note to 09_task.md/tasks.md (L-4).
4. (Optional) Build the client inside `_socket_timeout` in the remote test (L-5).

## Verdict

**APPROVED WITH OBSERVATIONS.** All cycle-1 findings are fixed. The offline suite, mypy and ruff
are green. The remote run passed on real program 1006 data (user-run, 17:25), and the download
and stack-upgrade changes in the tree are correct and well tested. Only five Low observations
remain, and none of them blocks the commit. Still with the user: running the manual DS9 test with
program 1006 (`evidence/manual-test-script.md`) and ticking that criterion. Neither is a finding
of this review.
