# QA Report - roman-explorer core

## Summary
- Date: 2026-12-09 19:22
- QA round: 1/3
- Status: REJECTED
- Total requirements: 19 (FR-1 to FR-19)
- Requirements met: 18
- Bugs found: 2 (1 High, 1 Low)

No web UI: every requirement was checked by running the `roman` CLI (commit `860d4b3`)
against the real MAST with public program 1006 data, plus the test suites and the CI file.
The command log, measurements and screenshots are in `evidence/qa/qa-run.md`.

## Requirements Verified
| ID | Requirement | Status | Evidence |
|----|-------------|--------|----------|
| FR-1 | Search by target, coordinates+radius, program, filter, level; combinable; table | PASSED | qa-run.md "Search": program+filter+level, cone (2′), target "LMC" (30′) at L3 |
| FR-2 | Download of a search or an ID into a cache; complete skipped, incomplete fetched again | PASSED | qa-run.md "Download": `--from` (3 × ~207 MB `_cal`), L3 skycell ID (466 MB `_coadd`), second run "already downloaded, skipped"; incomplete-file re-fetch by offline tests (size mismatch, stream cut) |
| FR-3 | Retry with backoff and time limit; clear message when exhausted | PASSED | offline tests (`tests/test_archive.py`: timeout → success after retries, exhausted → `MastUnavailable`, 404 not retried); not provoked live |
| FR-4 | Identical search reused < 24 h; refresh option | PASSED | qa-run.md: "search served from cache (0.0 h old)"; `--refresh` queries again |
| FR-5 | Credential from the environment, never on disk/logs/output | PASSED | qa-run.md "Credential": fake token refused with a clear message; 0 occurrences in `--debug` output and in cache/download files |
| FR-6 | Decompose dataset IDs; invalid component named | PASSED | qa-run.md "Errors": `detector: expected wfi01 to wfi18, got 'wfi99'`; skycell `skycell filter ... got 'f999'`; `tests/test_ids.py` |
| FR-7 | Open L2 and L3: image, err, dq, WCS, meta, unit | PASSED | real L2 (4088², DN/s) and L3 (5000², MJy/sr) opened; arrays equal those written to FITS |
| FR-8 | L1 metadata; image request → explanatory error | PASSED | offline tests on synthetic L1 (`tests/test_io.py`); no real L1 downloaded |
| FR-9 | Quality mask on demand | PASSED | offline tests (`TestApplyDq`); real dq read (0.82% DO_NOT_USE) |
| FR-10 | Summary: level, filter, detector, exposure time, center, size | PASSED | qa-run.md "Info" (L2 and L3); DN/s on L2 matches the file (`cal_step.flux` INCOMPLETE) |
| FR-11 | FITS SCI/ERR/DQ, DS9-readable astrometry, main metadata | PASSED (automated part) | qa-run.md "FITS": verify passes, FILTER/DETECTOR/EXPTIME/PROGRAM/DATE-OBS present, data and dq identical; DS9 itself is the manual criterion (pending @aliothbl) |
| FR-12 | Unit kept; max astrometry error in the header | PASSED | BUNIT DN/s / MJy sr-1; WCSERRMX 0.0057″ (L2 SIP), 0.0046″ (L3 TAN); sampled FITS−gwcs ≤ WCSERRMX |
| FR-13 | Preview with stretch (asinh default) and RA/Dec axes | PASSED | `evidence/qa/FR-13-preview-axes.png`, `FR-13-l3-preview-axes.png` |
| FR-14 | Reduced PNG without axes, max size, transparent bad pixels | FAILED | BUG-02: 7% transparent at 1024 px, 23% at 512 px on real data (`evidence/qa/BUG-02-preview-512-on-white.png`) |
| FR-15 | `search`, `download`, `info`, `preview`, `to-fits` | PASSED (BUG-01 Low) | all five run on real data; `search -o` does not create a missing folder |
| FR-16 | Help per command, exit ≠ 0, readable errors without traceback | PASSED | qa-run.md "Errors and help": exit 1 (errors) / 2 (usage), no traceback without `--debug` |
| FR-17 | Offline default suite; remote group run by hand | PASSED | 339 passed offline (3.11 and 3.12); `-m remote` 3 passed (17:20) |
| FR-18 | README (install, example, commands, astrometry) + BSD-3-Clause | PASSED | README.md, LICENSE; verify ticked (commit `39f5366`) |
| FR-19 | CI: lint, types, tests on 3.11 and 3.12 on push/PR | PASSED (file) | `.github/workflows/ci.yml`; suite run locally on 3.12; not yet run on GitHub (branch not pushed) |

## E2E Tests Run
| Flow | Result | Notes |
|------|--------|-------|
| search (program/filter/level) → `-o` table → `download --from` → info → to-fits → FITS check (L2) | PASSED | 3 real `_cal` files; BUG-01 hit first (missing `tmp/qa/`) |
| search (target, L3) → download skycell ID → info → preview `--axes` → to-fits (L3) | PASSED | 466 MB `_coadd`; TAN WCS, 0.0046″ |
| repeated search (cache) and `--refresh` | PASSED | |
| repeated download (skip) | PASSED | |
| invalid IDs, missing options, missing file, invalid token | PASSED | exit 1/2, readable messages, token never shown |
| bare PNG at 1024 and 512 px | FAILED | BUG-02 |
| DS9 visual check of the FITS | NOT RUN | manual criterion, @aliothbl |

## Accessibility
- Not applicable: no web UI (library + CLI). CLI messages are plain text with `error:`/`warning:`/`info:` prefixes; the axes preview names the flagged-pixel color in a legend (not color alone).

## Bugs Found
| ID | Description | Severity | Evidence |
|----|-------------|----------|----------|
| BUG-02 | Reduced PNG: a block with any bad pixel is transparent → 7–23% holes on real data | High | evidence/qa/BUG-02-preview-512.png, evidence/qa/BUG-02-preview-512-on-white.png |
| BUG-01 | `search -o` does not create a missing parent folder (preview/to-fits do) | Low | evidence/qa/qa-run.md |

## Conclusion
The core works end to end on real Roman data: search (all filters), download of one science
file per dataset (L2 and L3), cache, credential handling, summary, preview with axes and
FITS conversion with an astrometry error of about 0.005″. The round is REJECTED by one
requirement: FR-14's shareable PNG is degraded on real data (BUG-02), which the synthetic
fixtures could not reveal. Next: `sdd-fix-bugs` for BUG-02 and BUG-01, then QA round 2.
Note: the acceptance criterion for FR-13/FR-14 in main.md is ticked by its `verify` (synthetic
tests) and its wording ("bad dq transparent") still holds; reopening it is the user's call.
