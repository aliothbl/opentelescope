# QA Report - roman-explorer core

## Summary
- Date: 2026-12-09 19:48
- QA round: 2/3
- Status: APPROVED
- Total requirements: 19 (FR-1 to FR-19)
- Requirements met: 19
- Bugs found: 0 new; BUG-01 and BUG-02 (round 1) verified fixed

Round 2 re-tests the two bugs fixed in commit `771fe5e` and re-runs the main flows on the
real program 1006 files downloaded in round 1 (`tmp/qa/files/`, not committed), at commit
`ce0878a`. Round 1 results for the requirements not touched by the fixes still hold (see
`qa-report.md` and `evidence/qa/qa-run.md`); the regression sweep below re-checks the flows.

## Requirements Verified
| ID | Requirement | Status | Evidence |
|----|-------------|--------|----------|
| FR-1 | Search, combinable filters, table | PASSED | round 1; round 2 search `-o` into a new folder (BUG-01) and cached search |
| FR-2 | Download into a cache; complete skipped | PASSED | round 1; round 2 `download --from` → 3 × "already downloaded, skipped" |
| FR-3 | Retry/backoff, clear message | PASSED | round 1 (offline tests); suite 342 passed |
| FR-4 | 24 h search cache, refresh | PASSED | round 2: "served from cache (2.2 h old)" |
| FR-5 | Credential never shown or stored | PASSED | round 1 (code not touched by the fixes) |
| FR-6 | ID decomposition, invalid component named | PASSED | round 1 (code not touched) |
| FR-7 | Open L2/L3 | PASSED | round 2: WFI02 L2 opened and converted |
| FR-8 | L1 metadata, explanatory error | PASSED | round 1 (offline tests) |
| FR-9 | Quality mask on demand | PASSED | round 1 (offline tests) |
| FR-10 | Summary | PASSED | round 2: `info` WFI02 (F213, 66.4119 s, center from wcs, 4088², DN/s) |
| FR-11 | FITS SCI/ERR/DQ with metadata | PASSED (automated part) | round 2: `to-fits -o DIR/` on WFI02; verify passes; SCI/DQ identical; headers complete. DS9 = manual criterion (@aliothbl) |
| FR-12 | Unit + max astrometry error | PASSED | WFI02: BUNIT DN/s, WCSERRMX 0.0089″, sampled FITS−gwcs ≤ WCSERRMX |
| FR-13 | Preview with stretch and RA/Dec axes | PASSED | round 2: `--axes --stretch linear --pmin 1 --pmax 99` on WFI02 (tmp/qa2/wfi02-axes.png) |
| FR-14 | Reduced PNG, max size, transparent bad pixels | PASSED | BUG-02 verified: L2 512 px 0.0027% transparent (was 22.8%), 1024 px 0.019% (was 7.2%), default 2048 px 0.12%; L3 512 px 7.1% = exactly the skycell area without coverage (`evidence/qa/BUG-02-fixed-512-on-white.png`, `evidence/qa/FR-14-l3-fixed-512-on-white.png`) |
| FR-15 | Five commands | PASSED | BUG-01 verified: `search -o tmp/qa2/new/found.ecsv` creates the folder |
| FR-16 | Help, exit codes, readable errors | PASSED | round 1; round 2 `info` on a missing path → `error: no such file: ...` exit 1 |
| FR-17 | Offline suite; remote group | PASSED | `uv run pytest`: 342 passed, 3 deselected (commit `771fe5e`) |
| FR-18 | README + license | PASSED | round 1 (unchanged) |
| FR-19 | CI workflow | PASSED (file) | round 1; not yet run on GitHub (branch not pushed) |

## E2E Tests Run
| Flow | Result | Notes |
|------|--------|-------|
| BUG-01: `search -o` into a missing folder | PASSED | folder created, 3 rows written |
| BUG-02: bare PNG of the real L2 at 512 / 1024 / 2048 px | PASSED | 0.0027% / 0.019% / 0.12% transparent |
| Bare PNG of the real L3 coadd at 512 px | PASSED | transparent only where the skycell has no coverage |
| info → preview `--axes` (custom stretch) → to-fits `-o DIR/` on WFI02 | PASSED | WCSERRMX 0.0089″ |
| cached search, `download --from` with complete files | PASSED | |
| DS9 visual check | NOT RUN | manual criterion, @aliothbl |

## Accessibility
- Not applicable: no web UI (library + CLI); unchanged from round 1.

## Bugs Found
| ID | Description | Severity | Evidence |
|----|-------------|----------|----------|
| — | No new bugs. BUG-01 and BUG-02 Verified. | — | bugs.md |

## Conclusion
All 19 requirements pass on real Roman data. The only acceptance criterion still open is the
manual one (program 1006 ID → DS9 with correct coordinates), which @aliothbl runs with
`evidence/manual-test-script.md`. Next step: feature review (`sdd-review-feature`). QA
APPROVED does not close the SPEC; closing is the user's decision.
