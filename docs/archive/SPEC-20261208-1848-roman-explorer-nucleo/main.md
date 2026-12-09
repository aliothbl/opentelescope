# SPEC-20261208-1848: roman-explorer core

**Status:** done
**Size:** L
**Owner:** @aliothbl
**Created:** 2026-12-08 18:48
**Activated:** 2026-12-08 18:48
**Completed:** 2026-12-09 20:21
**Paused at:** —
**Final commit:** `0cc1ac4`
**Keywords:** roman, mast, asdf, fits, wfi, astroquery, roman_datamodels, preview
**Features:** archive, io, viz, cli
**Branch:** feat/roman-explorer-nucleo
**Program:** —
**Workspace:** —
**Origin:** user on 2026-12-08 18:48
**Summary:** Core of the roman-explorer Python package: search and download Roman WFI images from MAST, open ASDF, render PNG and convert to FITS, via API and CLI.
**PRD:** prd.md (2026-12-08 19:18)
**TechSpec:** techspec.md (2026-12-08 19:54)
**Tasks:** tasks.md
**QA:** qa-report-02.md (round 2, 2026-12-09 19:48: APPROVED); qa-report.md (round 1, 2026-12-09 19:22: REJECTED)
**Bugs:** bugs.md (BUG-01 Low, BUG-02 High; fixed 2026-12-09 19:45, verified in QA round 2 19:48)
**Bugfix:** bugfix-report.md (2026-12-09 19:45, commit `771fe5e`)
**Review:** review-report.md (cycle 1, 2026-12-09 19:57: APPROVED WITH OBSERVATIONS, 3 Lows — fixed 2026-12-09 20:02)
**Evidence:** evidence/qa/ (qa-run.md + PNGs), evidence/manual-test-script.md
**Language:** English for code, product and docs (user decision 2026-12-08 20:18; translated 2026-12-08 20:23)

## Goal

Roman data is published on MAST in ASDF, a format poorly supported by everyday astronomy tools. The roman-explorer core solves the path "MAST ID → local file → summary → PNG → FITS that opens in DS9" end to end, through a simple Python API and the `roman` CLI. It is the base on which the color and catalog modules are built later.

## Scope

**IN:**
- Package `src/roman_explorer/` with `pyproject.toml` (Python ≥ 3.11, uv), `color`/`catalog` extras declared but empty.
- `ids.py`: dataset ID parser (`r0000101001001001001_0002_wfi01_f158`) into a dataclass.
- `archive.py`: `search` (target, coordinates, program, filter, level) and `download` with cache, retry with backoff, configurable timeout, 24 h search cache and optional `MAST_API_TOKEN`.
- `io.py`: `open_image` for L2 (`ImageModel`) and L3 (`MosaicModel`) exposing data/err/dq/wcs/meta; `summary`; L1 metadata only.
- `viz.py`: `preview` (asinh, percentiles, RA/Dec axes) and `save_png` (bad dq = transparent).
- `convert.py`: `to_fits` with SCI/ERR/DQ, approximate SIP WCS and main metadata in the header.
- `cli.py` (typer): `search`, `download`, `info`, `preview`, `to-fits`.
- Offline tests with synthetic ASDF (`maker_utils`), simulated MAST, `@pytest.mark.remote` for the real network; project CI (ruff, mypy, pytest on 3.11 and 3.12); README and LICENSE.

**OUT:**
- `color.py` and `catalog.py` (their own SPECs, after the "real ID to FITS" gate).
- Reduction from L1 (the job of `romancal`), spectroscopy (grism/prism), web interface.
- Introductory notebook (comes with the first real image used as an example, if the PRD decides so).

## Invariants

- NEVER commit data: `data/`, `*.asdf` and `*.fits` stay in `.gitignore`.
- NEVER let the default test suite access the network; only `remote` tests, run by hand.
- NEVER write the MAST token to disk, logs or the repository; only read it from `MAST_API_TOKEN`.
- ALWAYS have public functions take and return simple types (Path, ndarray, Table).

## Implementation

`src/` layout, one module per responsibility. `archive` wraps `astroquery.mast.MastMissions(mission="roman_wfi")` and `tenacity` (updated 2026-12-08 19:54, techspec); `io` wraps `roman_datamodels.open`; `viz` uses `astropy.visualization` + matplotlib; `convert` uses `astropy.io.fits` + the `gwcs` SIP approximation; `cli` is a thin layer over the public functions. Details and pinned versions in techspec.md.

### Data model

| Entity | Fields / change |
|---|---|
| DatasetId | program, plan, pass, segment, observation, visit, exposure, detector (wfi01–wfi18), filter |
| RomanImage | data, err, dq, wcs, meta, level (L1/L2/L3), unit |
| Cache | configurable directory; searches valid for 24 h; files skipped if same size |

<!-- Alternatives: use romancal to open files — rejected: heavy dependency and the core does not reduce data; FITS as the internal format — rejected: loses the gwcs and ASDF metadata. -->

## Risks

- Roman search on MAST times out under load — mitigation: retry with backoff, configurable timeout and cache of searches and files.
- `roman_datamodels` and `asdf` change often and break compatibility — mitigation: versions pinned in the first code commit and CI that flags the breakage.
- The gwcs SIP approximation may be off at the detector edges — mitigation: measure the error in the test and record the bound in the README.
- Little public data early in the mission (science operations start 2027-01-01) — mitigation: tests with synthetic ASDF; a real ID chosen in the PRD for the manual test.

## Success signals

- Starting from a real MAST ID, you get to a PNG and to a FITS that opens in DS9 with correct coordinates, without writing code.

## Acceptance criteria

- [x] `ids.parse_id` decomposes valid IDs and rejects invalid ones pointing at the wrong component (covers FR-6) (2026-12-09 07:12, commit `2ce0b71`, verify: exit 0) | verify: `uv run pytest tests/test_ids.py`
- [x] `archive.search`/`download` apply filters, file and search cache (24 h), retry with time limit and credential from the environment only (simulated MAST) (covers FR-1, FR-2, FR-3, FR-4, FR-5) (reopened 2026-12-09 12:37: ticked early after task 6.0 (search only); verify strengthened to require download tests) (2026-12-09 16:24, commit `2ce9a06`, verify: exit 0) | verify: `uv run pytest tests/test_archive.py && grep -q "def test_.*download" tests/test_archive.py`
- [x] `io.open_image` opens synthetic L2 and L3 with data/err/dq/wcs/meta and unit, L1 metadata only, dq mask on demand and `summary` (covers FR-7, FR-8, FR-9, FR-10) (2026-12-09 08:43, commit `664058c`, verify: exit 0) | verify: `uv run pytest tests/test_io.py`
- [x] `viz.preview` produces a figure with RA/Dec axes when there is a WCS and `viz.save_png` produces a reduced PNG with bad dq transparent (covers FR-13, FR-14) (2026-12-09 11:27, commit `f493cc3`, verify: exit 0) | verify: `uv run pytest tests/test_viz.py`
- [x] `convert.to_fits` writes SCI/ERR/DQ with WCS, unit, metadata and the maximum astrometry error in the header (covers FR-11, FR-12) (2026-12-09 11:07, commit `0dde5de`, verify: exit 0) | verify: `uv run pytest tests/test_convert.py`
- [x] CLI `search`, `download`, `info`, `preview`, `to-fits` work on fixtures, with help and exit code ≠ 0 on error (covers FR-15, FR-16) (2026-12-09 16:37, commit `19443bb`, verify: exit 0) | verify: `uv run pytest tests/test_cli.py`
- [x] Clean lint and types and the project CI workflow present (covers FR-19) (2026-12-08 21:08, commit `1dc11c7`, verify: exit 0) | verify: `uv run ruff check . && uv run mypy src && test -f .github/workflows/ci.yml`
- [x] Default suite runs without network; tests against the real MAST marked `remote` (covers FR-17) (reopened 2026-12-09 06:20: verify strengthened to require ≥1 collected `remote` test) (2026-12-09 17:30, commit `39f5366`, verify: exit 0) | verify: `uv run pytest -m "not remote" && uv run pytest -m remote --collect-only -q`
- [x] README and BSD-3-Clause LICENSE present (covers FR-18) (reopened 2026-12-09 06:20: verify strengthened to require install and usage sections) (2026-12-09 17:30, commit `39f5366`, verify: exit 0) | verify: `grep -q "BSD 3-Clause" LICENSE && grep -q "^## Install" README.md && grep -q "roman to-fits" README.md`
- [x] From a real program 1006 ID, `download → info → preview → to-fits` run in sequence and the FITS opens in DS9 with correct coordinates (covers FR-2, FR-11) (changed 2026-12-09 17:08 from program 1004, which has no public data yet; user: "Use program 1006 (Recommended)") | evidence: manual @aliothbl (2026-12-09 20:15, commit `6bc31af`, evidence: evidence/manual-test-script.md)
