# Feature: archive

**Keywords:** mast, roman_wfi, astroquery, MastMissions, search, download, cache, retry, tenacity, token, dataset id, skycell
**Main files:**
  - src/roman_explorer/archive.py
  - src/roman_explorer/ids.py
  - src/roman_explorer/config.py
  - src/roman_explorer/errors.py
  - tests/test_archive.py, tests/test_ids.py, tests/test_config.py, tests/fakes.py
  - tests/remote/test_mast_live.py, tests/data/roman_wfi_columns.json
**Summary:** Searches the MAST `roman_wfi` mission with retry and a 24 h search cache, downloads one science ASDF per dataset into an atomic file cache, and parses/validates Roman dataset IDs.

## Specs for this feature
### Completed
- SPEC-20261208-1848-roman-explorer-nucleo | 2026-12-09 | `12c2cef` | roman-explorer core
### Planned (future/)
- (none in `future/` on this branch; phase-2 drafts — release/PyPI + search by date, AWS — live on branch `docs/phase2-specs`)

## Current state
`archive.search(target | ra/dec + radius, program, filter, level="L2", limit=5000, refresh, settings)` builds `query_criteria` on `MastMissions(mission="roman_wfi")` with the real column names `fileSetName` (dataset), `program`, `optical_element` (upper case) and `productLevel` (digit strings: query "2"/"3"; rows read "1, 2, 4" for exposures, "3, 4" for skycells). The table carries `meta["roman_explorer"] = {query, created_at}`; identical normalized queries are served from `<cache>/searches/<sha256>.ecsv` for 24 h (`refresh=True` bypasses). A result with exactly `limit` rows emits `TruncatedSearchWarning` (also from cache).

`archive.download(products, dest=None, *, level=None, settings, progress)` accepts a search table, an ID or a list. Each dataset resolves to a canonical ID (exposure IDs via `ids.parse_id`; L3 skycell IDs `r<prog5>_p_v<14 digits>_<cell>_<filter>`) and a level: explicit `level` → search metadata level → single-level `productLevel` → ID kind (exposure L2, skycell L3). From `get_product_list` it keeps only the `.asdf` with the level's suffix (`_cal` L2, `_coadd` L3, `_uncal` L1; `file_suffix` column, file name as fallback) — an L2 dataset lists ~24 products including ~15 CRDS reference files up to 738 MB. Files go to `<cache>/files/<dataset>/<file>` (or `dest`); each attempt downloads into a private `.download-*` dir next to the target with `download_file(..., cache=False, verbose=True)`, checks the MAST `size`, then `os.replace`s; a complete same-size file is skipped; dirs older than 24 h are cleaned.

Robustness: tenacity retry with exponential backoff on timeouts, connection errors, HTTP 5xx/429, `ChunkedEncodingError`, astroquery `TimeoutError`; 4xx not retried. Errors: `MastUnavailable` (attempts exhausted), `AuthRequired` (401/403, `LoginError`), `MastQueryError` (rejected query, unknown target, no science product), `UnexpectedMastResponse` (unreadable/missing column, size mismatch), `InvalidDatasetId` (component, expected, got). Settings: cache dir (`ROMAN_EXPLORER_CACHE` → `$XDG_CACHE_HOME/roman-explorer` → `~/.cache/roman-explorer`), timeout 120 s, retries. The token comes only from `MAST_API_TOKEN` and never reaches the cache key, cache files, logs or output.

Validated on real data (2026-12-09): program 1006 public L2 (F213/F062) and L3; remote tests `uv run pytest -m remote` pass.

## Active architectural decisions
- DEC-20261209-1620-astroquery-client-timeout [active] (SPEC-20261208-1848-roman-explorer-nucleo) — astroquery reads `conf.timeout` only when the client is built and some calls use a bare `requests.get`: `_client` builds `MastMissions` inside `conf.set_temp`, mounts an adapter with a default (connect, read) timeout and every exchange runs under a temporary `socket.setdefaulttimeout`. Trade-off: touches process-global socket state for the duration of a call.
- DEC-20261209-1620-raise-5xx-before-astroquery [active] (SPEC-20261208-1848-roman-explorer-nucleo) — a session response hook raises HTTP 5xx before astroquery folds 500 into `InvalidQueryError`, so server errors are retried instead of reported as bad queries.
- DEC-20261209-1620-per-file-download [active] (SPEC-20261208-1848-roman-explorer-nucleo) — per-file `download_file` into a private dir + size check + `os.replace`, never `download_products`; progress hidden by raising astroquery's log level, never `verbose=False` (which buffers the whole file in memory).
- DEC-20261209-1648-one-science-file-per-dataset [active] (SPEC-20261208-1848-roman-explorer-nucleo) — download only the level's science file (`_cal`/`_coadd`/`_uncal`), not every product MAST lists. Trade-off: catalogs/segmentation maps need a later option.
- DEC-20261209-1620-inject-fake-at-mastmissions [active] (SPEC-20261208-1848-roman-explorer-nucleo) — tests patch `archive.MastMissions` (not `_client`), so the client/timeout/hook logic runs in every offline test.

## Alternatives considered and rejected
- SPEC-20261208-1848-roman-explorer-nucleo | `download_products(..., flat=True)` into a temp dir — rejected at 2026-12-09 16:20. No size check per file, downloads every listed product, and `verbose=False` buffers in memory.
- SPEC-20261208-1848-roman-explorer-nucleo | `<file>.part` next to the target — rejected at 2026-12-09 16:20. A private directory per attempt avoids clashes between concurrent processes and is cleaned up as a unit.

## Gotchas
- SPEC-20261208-1848-roman-explorer-nucleo | `productLevel` holds digit lists, not "L2" (2026-12-09 16:48) — query with `_LEVEL_VALUES` ("2"), and never infer the level from a multi-level value ("1, 2" would pick `_uncal`). A wrong value returns 0 rows, indistinguishable from "no public data": the remote test probes without the level filter before skipping.
- SPEC-20261208-1848-roman-explorer-nucleo | MAST lists CRDS reference files with each dataset (2026-12-09 16:48) — never download "all .asdf products" (GBs per dataset).
- SPEC-20261208-1848-roman-explorer-nucleo | astroquery `download_file` swallows `HTTPError` into `("ERROR", msg)` (2026-12-09 16:20) — rebuild it into `HTTPError`/`ConnectionError` so the retry sees it.
- SPEC-20261208-1848-roman-explorer-nucleo | the search cache ignores the token (2026-12-09 20:02) — after setting `MAST_API_TOKEN`, search with `refresh=True`/`--refresh` (README note).
- SPEC-20261208-1848-roman-explorer-nucleo | never set the astroquery logger to DEBUG (2026-12-09, task 6.0 review L-4) — it logs the session cookie carrying the token.
