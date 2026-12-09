# Review: Task 07 - `archive.download` — file cache and atomic download

**Reviewer:** AI Code Reviewer
**Date:** 2026-12-09
**Task file:** 07_task.md
**Review cycle:** 2/3
**Status:** APPROVED WITH OBSERVATIONS

## Summary

Cycle 2 checks the cycle-1 fixes in the uncommitted working tree: the download part of `src/roman_explorer/archive.py`, `tests/fakes.py`, the download tests in `tests/test_archive.py` and `techspec.md`. The fix decisions are in the journal entry "task 7.0 cycle-1 fixes" (2026-12-09 16:18). The task 8.0 changes in the same tree (`cli.py`, `test_cli.py`, `test_config.py`) and the untracked `tests/remote/` (task 9.0) are out of scope and were not reviewed.

I checked every cycle-1 finding against the installed astroquery 0.4.12, requests 2.34.2 and urllib3 2.8.0, not only against the fake. All of them are fixed:

| Cycle-1 finding | Status | How it was checked |
|---|---|---|
| C-1 `ChunkedEncodingError` not retried | ✅ Fixed | `_is_transient` (archive.py:352-366) now includes `ChunkedEncodingError` and `ContentDecodingError`. `requests/models.py:938-945` wraps only `ProtocolError`, `DecodeError`, `ReadTimeoutError` (→ `ConnectionError`) and `SSLError` (→ `requests.exceptions.SSLError`, a `ConnectionError`), so every mid-stream failure is now transient. **End-to-end check:** I pointed a real `MastMissions(mission="roman_wfi")` at a local socket server. The first answer announced `Content-Length: 100000`, sent 5000 bytes and closed. `archive._fetch` made 2 attempts and returned the complete 100000-byte file with no `.download-*` debris. A parametrized test covers both exceptions. |
| H-1 empty product list → `KeyError` | ✅ Fixed | `_science_products` (archive.py:429-453) checks `len(products) == 0` before `filter_products`. That matches the real path, where `_parse_result` returns `Table(products)` (missions.py:365-367), so an empty list gives a table with no columns. I confirmed the real exception: a client returning `Table([])` now gives `MastQueryError: MAST has no ASDF product for dataset X`, and `filter_products` is never reached. The `filename` column is also checked before filtering. Test: `test_no_product_at_all`. |
| M-1 `verbose=False` buffers the file in memory | ✅ Fixed | `download_file` is always called with `verbose=True`. `progress=False` raises astroquery's log level to WARNING for the call (`_astroquery_progress`, archive.py:492-507), and the original level is restored afterwards. In query.py:540-555 that sends the `ProgressBarOrSpinner` to a `StringIO` while `iter_content` still streams. The level is never lowered, so the task 06 L-4 constraint holds. |
| M-2 duplicate filenames | ✅ Fixed | Rows are deduplicated by filename with `setdefault`, keeping MAST order, the same way as `utils.remove_duplicate_products` in `download_products`. Test: `test_duplicate_file_names_downloaded_once`. |
| L-1 stale `.download-*` dirs | ✅ Fixed | `_remove_stale_workdirs` (archive.py:480-489) removes directories older than 24 h and keeps recent ones, which may belong to a parallel run. Test: `test_stale_workdirs_are_removed`. |
| L-2 techspec text | ⚠️ Mostly fixed | The deviation block, the "On-disk cache" entry, "Download" and the test-injection text are updated. Three `.part` mentions are left (see L-1 below). |
| L-3 `# type: ignore[misc]` | ✅ Fixed | `functools.partial(_science_products, client, dataset)` (archive.py:205). |

I found no new Critical, High or Medium issues. Typecheck passes, the full suite passes (318), and `ruff check` is clean. `ruff format --check` fails, but only on the untracked `tests/remote/test_mast_live.py` (task 9.0, created at 16:19 during this review), which is outside this task's scope. The task 7.0 files are formatted.

## Files Reviewed

| File | Status | Findings |
|------|--------|----------|
| src/roman_explorer/archive.py (download part, `_is_transient`) | ✅ OK | 1 Low (L-3) |
| tests/fakes.py | ✅ OK | 0 |
| tests/test_archive.py (download part) | ✅ OK | 1 Low (L-2) |
| docs/active/SPEC-20261208-1848-roman-explorer-nucleo/techspec.md | ⚠️ Issues | 1 Low (L-1) |

## Findings

### 🔴 Critical

No critical findings.

### 🟠 High

No high findings.

### 🟡 Medium

No medium findings.

### 🟢 Low

**L-1 — The techspec still mentions `.part` for the download in three places** (`techspec.md:9`, `:133`, `:183`). Line 9 (overview) says "atomic downloads (`.part` followed by rename ...)". Line 133 (test plan) says "a complete file is skipped and a `.part`/mismatched size is downloaded again". Line 183 (Key Decisions) says "Atomic download (`.part` + `os.replace`)". Lines 96 and 101 describe the private `.download-*` directory correctly, so the document now contradicts itself. Replace these with "private `.download-*` directory + `os.replace`". The `<out>.part` at line 86 belongs to `convert` and is correct. Optionally, the "Retry (FR-3)" paragraph could also list `ChunkedEncodingError`/`ContentDecodingError` among the transient errors. The deviation block already says this.

**L-2 — The progress test sets `Logger.level` directly** (`tests/test_archive.py:580`). `monkeypatch.setattr(astroquery_log, "level", logging.INFO)` skips `Logger.setLevel`, so the logging module's per-logger `_cache` is not cleared on setup or on undo. The test passes because the code calls `setLevel` in between. Still, after undo, `isEnabledFor` on the astroquery logger can return a stale answer in later tests. A cleaner version:

```python
previous = astroquery_log.level
astroquery_log.setLevel(logging.INFO)
request.addfinalizer(lambda: astroquery_log.setLevel(previous))
```

(or a small fixture that does the same).

**L-3 — `_astroquery_progress` changes a process-wide logger** (`src/roman_explorer/archive.py:492-507`). Like `_socket_timeout`, raising astroquery's level affects other threads while a download runs. `_socket_timeout` documents this ("The default is process-wide ..."), but `_astroquery_progress` does not. Add one sentence to its docstring. No code change is needed.

## ✅ Positive Highlights

- C-1 is fixed in the shared `_is_transient`, so `search` also benefits: a cut stream on a large result is now retried there too. The comment explains why `requests` needs the extra classes.
- The H-1 fix goes further than requested: it checks for an empty list and for a missing `filename` column, both before the real `filter_products` can fail with a bare `KeyError`.
- The M-1 fix is a good use of astroquery's own mechanism (`progress_stream = StringIO` above INFO) instead of `verbose=False`. It restores `level`, not the effective level, so a `NOTSET` logger comes back as `NOTSET`.
- The stale-directory sweep is deliberately conservative (24 h) so it cannot break a parallel download. A test checks both the old and the recent case.
- The fake now models the real astroquery failures: a column-less `Table()` and `ChunkedEncodingError`/`ContentDecodingError` that leave a half-written file. The journal records the correction to the 16:07 decision as a new append-only entry, as cycle 1 asked.
- The techspec deviation block (tasks 6.0–7.0) is a dense, dated summary that tasks 8.0 and 9.0 can rely on.

## Standards Compliance

Standards source: CLAUDE.md (stack, commands, English for public code), `pyproject.toml` ruff/mypy configuration (line-length 100), the established style of `archive.py` from task 6.0. CONSTITUTION.md has no principles yet.

| Standard | Status |
|----------|--------|
| Project code conventions | ✅ |
| Lint (`ruff check .`) | ✅ All checks passed |
| Format (`ruff format --check .`) | ✅ for task 7.0 files (fails only on the untracked `tests/remote/test_mast_live.py`, task 9.0, out of scope) |
| Typecheck (`mypy src`) | ✅ no issues in 10 source files |
| Project language/runtime (Python 3.11+, English) | ✅ |
| Error contract (only `RomanExplorerError` subclasses leave the public API) | ✅ (C-1 fixed and checked end to end) |
| Retry policy FR-3 (product list and each file) | ✅ |
| Task requirements (7.1–7.5) | ✅ (7.2 empty response: H-1 fixed) |
| Tests (`uv run pytest`: 318 passed) | ✅ |

## Recommendations

1. L-1: replace the three remaining `.part` mentions in `techspec.md` (lines 9, 133, 183).
2. L-2: set the astroquery log level in the test with `setLevel` and a finalizer.
3. L-3: add a one-line process-wide note to the `_astroquery_progress` docstring.
4. Outside this task: run `uv run ruff format tests/remote/test_mast_live.py` before committing task 9.0. Otherwise the lint gate fails for the whole tree.

## Verdict

**APPROVED WITH OBSERVATIONS.** All cycle-1 findings are fixed, and the Critical (C-1) and High (H-1) fixes were checked against the real astroquery 0.4.12 / requests 2.34.2 code paths, C-1 end to end with a real `MastMissions` client and a truncating server. Only three Low findings are left (documentation and test hygiene), and none blocks the task. Task 7.0 can be committed, and with task 6.0 it closes the `archive` criterion in main.md. Commit only the task 7.0 files (`archive.py`, `tests/fakes.py`, `tests/test_archive.py`, `techspec.md`, journal, this review), not the task 8.0/9.0 work in the same tree.
