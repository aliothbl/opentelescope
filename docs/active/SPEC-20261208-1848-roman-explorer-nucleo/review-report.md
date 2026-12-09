# Code Review Report - roman-explorer core (SPEC-20261208-1848-roman-explorer-nucleo)

## Summary
- Date: 2026-12-09
- Branch: feat/roman-explorer-nucleo (base: main, 26 commits)
- Review cycle: 1/3
- Status: APPROVED WITH OBSERVATIONS
- Files modified: 27 in review scope (80 on the whole branch, including SDD bookkeeping)
- Lines added: 6,226 in scope (12,109 on the branch)
- Lines removed: 10 in scope (112 on the branch)

Scope reviewed: `src/roman_explorer/*` (archive, cli, config, convert, errors, ids, io, viz, _meta, `__init__`), `tests/*`, `README.md`, `pyproject.toml`, `.github/workflows/ci.yml`, `.gitignore`, `docs/ARCHITECTURE.md`. SDD bookkeeping (journal, generated indexes, task reviews) was not reviewed. The techspec "Deviations" blocks (tasks 3.0, 4.0, 5.0, 6.0–7.0, 9.0 and the BUG-02 change) were taken as the reference where they supersede older statements.

## Rules Conformance
| Rule | Status | Notes |
|------|--------|-------|
| Lint (`uv run ruff check .`) | OK | All checks passed |
| Format (`uv run ruff format --check .`) | OK | 25 files already formatted |
| Types (`uv run mypy src`, strict) | OK | No issues in 10 source files |
| English for code, messages and docs (CLAUDE.md) | OK | All user-facing text in English |
| Project layout (`src/` layout, one module per responsibility) | OK | Matches the techspec component list; `color`/`catalog` only as empty extras |
| No unauthorized dependencies | OK | Runtime deps match the techspec (plus `requests`, authorized in the 6.0–7.0 deviation); pins follow the 9.0 deviation; `uv lock --check` is consistent |
| Error-handling pattern (`errors.*` hierarchy → CLI `error:` / exit 1) | OK | Every expected failure is a `RomanExplorerError`; warnings are `RomanExplorerWarning` subclasses |
| Data never committed (`*.asdf`, `*.fits`, `/data/`) | OK | `.gitignore` updated |
| Default suite offline (invariant) | OK | autouse fixture blocks `connect`/`create_connection`/`getaddrinfo`; `remote` deselected via `addopts` |
| Token never on disk/logs/output (invariant, FR-5) | OK | Read from `MAST_API_TOKEN` at client build only; not in `Settings`, cache key, cache files or log; CLI never configures the astroquery logger and disables traceback locals |
| Temp files in the SPEC `tmp/` (R.12) | OK | Only the SPEC `tmp/` holds probes |

## Tech Spec Adherence
| Technical decision | Implemented | Notes |
|--------------------|-------------|-------|
| `MastMissions(mission="roman_wfi")`, columns isolated in `archive._COLUMNS` | YES | Column names confirmed by the remote test and saved in `tests/data/roman_wfi_columns.json` |
| tenacity retry: attempts + total delay, exponential wait, transient = timeout/connection/5xx/429; 4xx fails at once; `MastUnavailable` when exhausted | YES | `_with_retry`/`_is_transient`; 5xx hook so astroquery cannot fold 500 into `InvalidQueryError`; `LoginError` → `AuthRequired` |
| Timeouts (conf at build time, session adapter, temporary socket default) | YES | `_client`, `_TimeoutAdapter`, `_socket_timeout` (process-wide limitation documented) |
| Search cache: sha256 of normalized params, ECSV with `created_at`, 24 h TTL, `refresh`, token not in key | YES | Atomic write via `.part` + `os.replace`; unreadable/naive-timestamp cache ignored; write failure only logged |
| Download: one science file per dataset by level suffix, private `.download-*` dir, size check, `os.replace`, stale dir cleanup, complete file skipped | YES | Filenames reduced to `Path(...).name`; dataset dirs come from validated IDs (no path traversal) |
| `RomanImage` with copied arrays; L3 derived `dq`; nested plain `meta`; unit rule in `_infer_unit` | YES | File opened with `asdf.open` first inside an `ExitStack` (no handle leak) |
| `ImageSummary` with `center_source`, placeholders as unknown, L1 supported | YES | |
| FITS: PRIMARY + SCI/ERR/DQ, WCS on all three, `DQSOURCE`, `BUNIT` (`MJy sr-1`/`DN/s`), `WCSERRMX` on a 64x64 grid incl. edges, warnings instead of exceptions, `.part` + rename, `OutputExists` | YES | Verified by tests that compare SIP vs gwcs within `WCSERRMX` |
| viz: percentile interval over valid pixels, 4 stretches, cyan bad pixels in `preview`, transparent in `save_png`, valid-only block mean (BUG-02) | YES | `clip=False` checked: astropy's `invalid=-1` maps log/sqrt values below `vmin` to the under color, not the bad color |
| CLI: 5 commands, `--debug`, `-v`, textual `error:`/`warning:` prefixes, exit 1 / exit 2 | YES | Third-party warnings filtered unless `--debug` |
| CI on 3.11 and 3.12 with `uv sync --locked`, ruff, mypy, pytest | YES | |

## Tasks Verified
| Task | Status | Notes |
|------|--------|-------|
| 1.0 Skeleton, env, CI | COMPLETE | pyproject, lock, CI, LICENSE, `.gitignore` |
| 2.0 `ids.py` | COMPLETE | Per-component errors, filename suffix detected, `group_key` |
| 3.0 `io.py` + fixtures | COMPLETE | L1/L2/L3, catalog/reference/plain ASDF rejected, dq on demand |
| 4.0 `convert.py` | COMPLETE | SIP, `WCSERRMX`, no-WCS and bounding-box cases tested |
| 5.0 `viz.py` | COMPLETE | Plus BUG-02 fix with regression tests |
| 6.0 `archive.search` | COMPLETE | Filters, cache, retry, token, astroquery error mapping, real-client transport tests |
| 7.0 `archive.download` | COMPLETE | Cache/skip, partial, size mismatch, retry, private dir, stale cleanup |
| 8.0 `cli.py` | COMPLETE | Plus BUG-01 fix with regression test |
| 9.0 README, remote test, manual script | COMPLETE | `WCSERRMX` = 0.0057″ recorded; the manual DS9 acceptance criterion in `main.md` is still unticked (human evidence, outside code review) |

## Tests
- Total tests: 345 collected (342 in the default suite, 3 `remote` deselected and not run, per instructions)
- Passing: 342
- Failing: 0
- Coverage: omitted (no coverage tooling configured)

The tests are meaningful: they assert behavior, not just execution (e.g. SIP vs gwcs agreement at sample points, exact transparent-pixel counts, number of MAST calls for cache/retry, token absent from log text, exception text and every cache file, the file never appears under its final name on a size mismatch, real-process CLI runs for warning filtering). The fake MAST is injected at `archive.MastMissions`, so `_client`'s timeout/hook logic runs in every test. `ResourceWarning` is promoted to an error, which guards the "no open handle" decision.

## Findings
| Severity | File | Line | Description | Suggestion |
|----------|------|------|-------------|------------|
| Low | src/roman_explorer/cli.py | 342-345 | `roman preview --axes -o DIR/x.png` fails when the output folder does not exist (`error: [Errno 2] No such file or directory`, exit 1), while the bare PNG path (`save_png`), `to-fits` and, since BUG-01, `search -o` create it. Reproduced with `tmp/review_feature_probe.py`: without `--axes` exit 0, with `--axes` exit 1. Same class of defect as BUG-01. | `output.parent.mkdir(parents=True, exist_ok=True)` before `figure.savefig`, plus a test like `test_search_output_creates_missing_folders`. |
| Low | src/roman_explorer/errors.py | 77-78 | `NoWcs` is a public error that nothing raises or tests: the task 4.0/5.0 deviations replaced it with `NoWcsWarning`. A user catching `NoWcs` would never see it. | Remove it (or document it as reserved) so the error hierarchy matches the behavior. |
| Low | src/roman_explorer/archive.py / src/roman_explorer/cli.py | archive 179-183; cli 213, 252-254 | A search that reaches `limit` (default 5000) is truncated without notice: neither the API nor `roman search` says that more rows may exist. | Log a WARNING (and the CLI prints it) when `len(table) == limit`, e.g. "result truncated at 5000 rows; use --limit". |

No Critical, High or Medium findings.

## Strengths
- Careful failure handling around an unstable service: transient vs permanent errors are classified explicitly, astroquery's quirks (status strings from `download_file`, 500 folded into `InvalidQueryError`, `conf.timeout` read at build time, `verbose=False` buffering whole files) are handled and each is covered by a test.
- Download integrity: per-attempt private directory, size check before `os.replace`, the old complete file is left untouched on mismatch, killed-process leftovers are cleaned only after 24 h.
- Security of the credential is enforced by code and by tests (cache key, cache files, logs, exception text; traceback locals disabled; astroquery logger left alone because it would print the token cookie at DEBUG).
- Scientific faithfulness: the astrometry error of the SIP approximation is measured on a grid that includes the edges, ignores undefined gwcs points but refuses to report a broken approximation as accurate; L3 derived `dq` is labeled `DQSOURCE = 'derived'`.
- Docstrings document the non-obvious decisions (why `clip=False`, why `asdf.open` first, why the progress bar is hidden through the log level).

## Recommendations
- The `ValueError` → usage error (exit 2) mapping in `cli._handle_errors` treats every `ValueError` that escapes the library as an invalid argument. It is right for the validated arguments, but an internal `ValueError` (e.g. from a third-party writer) would also be shown as "Invalid value". Consider raising a dedicated argument-error subclass in the library and mapping only that one to exit 2.
- The search-cache key deliberately ignores the token. If MAST ever returns more rows to an authenticated search, a cached unauthenticated result would hide them for up to 24 h; mentioning `--refresh` after setting `MAST_API_TOKEN` in the README would cover it.
- `Settings.timeout`, `retries` and `max_wait` are only configurable from Python; a CLI option or environment variable would make FR-3's "configurable time limit" reachable from the command line.

## Conclusion
The implementation conforms to the PRD (FR-1..FR-19), the techspec including all its deviation blocks, and the project rules. Lint, format, strict mypy and the full offline suite (342 tests) pass. The three findings are Low and non-blocking: an inconsistent output-folder behavior in `preview --axes`, an unused public error class and a silent result truncation. Verdict: **APPROVED WITH OBSERVATIONS**. The manual "real ID → DS9" acceptance criterion remains open and needs the owner's evidence before the SPEC can close.
