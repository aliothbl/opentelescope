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
- SPEC-20261210-1711-mission-providers-mast | 2026-12-10 | `821c2fb` | mission providers: JWST and Hubble through MAST (Hubble with a CAOM fallback)
### Planned (future/)
- (none in `future/` on this branch; phase-2 drafts — release/PyPI + search by date, AWS — live on branch `docs/phase2-specs`)

## Current state
`archive.search(target | ra/dec + radius, program, filter, level="L2", limit=5000, refresh, settings)` builds `query_criteria` on `MastMissions(mission="roman_wfi")` with the real column names `fileSetName` (dataset), `program`, `optical_element` (upper case) and `productLevel` (digit strings: query "2"/"3"; rows read "1, 2, 4" for exposures, "3, 4" for skycells). The table carries `meta["roman_explorer"] = {query, created_at}`; identical normalized queries are served from `<cache>/searches/<sha256>.ecsv` for 24 h (`refresh=True` bypasses). A result with exactly `limit` rows emits `TruncatedSearchWarning` (also from cache).

`archive.download(products, dest=None, *, level=None, settings, progress)` accepts a search table, an ID or a list. Each dataset resolves to a canonical ID (exposure IDs via `ids.parse_id`; L3 skycell IDs `r<prog5>_p_v<14 digits>_<cell>_<filter>`) and a level: explicit `level` → search metadata level → single-level `productLevel` → ID kind (exposure L2, skycell L3). From `get_product_list` it keeps only the `.asdf` with the level's suffix (`_cal` L2, `_coadd` L3, `_uncal` L1; `file_suffix` column, file name as fallback) — an L2 dataset lists ~24 products including ~15 CRDS reference files up to 738 MB. Files go to `<cache>/files/<dataset>/<file>` (or `dest`); each attempt downloads into a private `.download-*` dir next to the target with `download_file(..., cache=False, verbose=True)`, checks the MAST `size`, then `os.replace`s; a complete same-size file is skipped; dirs older than 24 h are cleaned.

Robustness: tenacity retry with exponential backoff on timeouts, connection errors, HTTP 5xx/429, `ChunkedEncodingError`, astroquery `TimeoutError`; 4xx not retried. Errors: `MastUnavailable` (attempts exhausted), `AuthRequired` (401/403, `LoginError`), `MastQueryError` (rejected query, unknown target, no science product), `UnexpectedMastResponse` (unreadable/missing column, size mismatch), `InvalidDatasetId` (component, expected, got). Settings: cache dir (`ROMAN_EXPLORER_CACHE` → `$XDG_CACHE_HOME/roman-explorer` → `~/.cache/roman-explorer`), timeout 120 s, retries. The token comes only from `MAST_API_TOKEN` and never reaches the cache key, cache files, logs or output.

Validated on real data (2026-12-09): program 1006 public L2 (F213/F062) and L3; remote tests `uv run pytest -m remote` pass.

Missions (SPEC-20261210-1711): `roman_explorer.providers` — `Mission` (name, title, archive, provider, status, file_format, `mast_name`, `columns`, `level_values`, `level_suffixes`, `fixed_criteria`, `filter_wildcard`, `dq_bad_bits`, `caom_*`), `Provider` protocol, registry `missions()`/`get_mission()`/`get_provider()` (aliases: `hubble` → `hst`); planned missions (TESS, Gaia, Euclid, SDSS, Rubin) raise `MissionNotAvailable`. `MastProvider`: Roman → `archive.search/download` unchanged; JWST (`fileSetName`, `program`, `instrume`, `opticalElements` wildcard, `productLevel` "1/2/3", `exp_type=*IMAGE*`; files `_uncal`/`_cal`/`_i2d`) and HST (`sci_data_set_name`, `sci_pep_id`, `sci_instrume`, `sci_spec_1234` wildcard, `sci_obs_type=IMAGE`, no level column; files `_raw` / `_flc`>`_flt` / `_drc`>`_drz`) go through `archive._client(settings, mast_name)`, `_with_retry`, the 24 h search cache (mission in the key) and `_fetch`. Tables carry `meta["roman_explorer"]["mission"]` and `["source"]` (`mission`|`caom`). An empty HST search is retried in CAOM (`_query_caom`: `obs_collection=HST`, image, science, pagesize 3×limit; `_caom_to_mission` keeps 9-char datasets, upper-cases `obs_id`, `proposal_id` → int, `t_min` MJD → ISO) with `CatalogFallbackWarning`. Live-validated 2026-12-10: `tests/remote/test_missions_live.py` 7 passed; HST WFC3/IR M51 search → download → preview.

## Active architectural decisions
- DEC-20261209-1620-astroquery-client-timeout [active] (SPEC-20261208-1848-roman-explorer-nucleo) — astroquery reads `conf.timeout` only when the client is built and some calls use a bare `requests.get`: `_client` builds `MastMissions` inside `conf.set_temp`, mounts an adapter with a default (connect, read) timeout and every exchange runs under a temporary `socket.setdefaulttimeout`. Trade-off: touches process-global socket state for the duration of a call.
- DEC-20261209-1620-raise-5xx-before-astroquery [active] (SPEC-20261208-1848-roman-explorer-nucleo) — a session response hook raises HTTP 5xx before astroquery folds 500 into `InvalidQueryError`, so server errors are retried instead of reported as bad queries.
- DEC-20261209-1620-per-file-download [active] (SPEC-20261208-1848-roman-explorer-nucleo) — per-file `download_file` into a private dir + size check + `os.replace`, never `download_products`; progress hidden by raising astroquery's log level, never `verbose=False` (which buffers the whole file in memory).
- DEC-20261209-1648-one-science-file-per-dataset [active] (SPEC-20261208-1848-roman-explorer-nucleo) — download only the level's science file (`_cal`/`_coadd`/`_uncal`), not every product MAST lists. Trade-off: catalogs/segmentation maps need a later option.
- DEC-20261209-1620-inject-fake-at-mastmissions [active] (SPEC-20261208-1848-roman-explorer-nucleo) — tests patch `archive.MastMissions` (not `_client`), so the client/timeout/hook logic runs in every offline test.
- DEC-20261210-1723-provider-layer-over-archive [active] (SPEC-20261210-1711-mission-providers-mast) — one `Mission` per telescope + one `Provider` per archive on top of the unchanged `archive` module: Roman delegates to it (same signatures and cache keys), other MAST missions reuse its client, retry, cache and `_fetch`; `--mission` is the only user-facing switch. Trade-off: JWST/HST borrow `archive` private helpers (`_client`, `_with_retry`, `_fetch`...), so changing those affects every MAST mission.
- DEC-20261210-1655-hst-caom-fallback [active] (SPEC-20261210-1711-mission-providers-mast) — user's choice 2026-12-10 16:46 ("CAOM as fallback (Recommended)"): an empty `hst` mission search runs the same criteria in the MAST Observations catalog (CAOM), keeps classic 9-char datasets renamed to the `hst` columns, warns `CatalogFallbackWarning`; downloads keep the `hst` mission product list. Trade-off: one extra query on genuinely empty HST searches; HAP-only data is not offered; an empty fallback result is cached 24 h like any search.

## Alternatives considered and rejected
- SPEC-20261208-1848-roman-explorer-nucleo | `download_products(..., flat=True)` into a temp dir — rejected at 2026-12-09 16:20. No size check per file, downloads every listed product, and `verbose=False` buffers in memory.
- SPEC-20261208-1848-roman-explorer-nucleo | `<file>.part` next to the target — rejected at 2026-12-09 16:20. A private directory per attempt avoids clashes between concurrent processes and is cleaned up as a unit.
- SPEC-20261210-1711-mission-providers-mast | one module per telescope copying `archive.py` — rejected at 2026-12-10 17:23. Triples the retry/cache/download code.
- SPEC-20261210-1711-mission-providers-mast | CAOM (Observations) for every mission — rejected at 2026-12-10 17:23. Roman already uses `MastMissions`, whose columns are the ones users know; CAOM is only the HST fallback (DEC-20261210-1655-hst-caom-fallback).
- SPEC-20261210-1711-mission-providers-mast | HST through CAOM only — rejected at 2026-12-10 16:46 (user). The fallback keeps the `sci_*` columns of the Hubble search and recovers on its own when the mission index answers again.

## Gotchas
- SPEC-20261208-1848-roman-explorer-nucleo | `productLevel` holds digit lists, not "L2" (2026-12-09 16:48) — query with `_LEVEL_VALUES` ("2"), and never infer the level from a multi-level value ("1, 2" would pick `_uncal`). A wrong value returns 0 rows, indistinguishable from "no public data": the remote test probes without the level filter before skipping.
- SPEC-20261208-1848-roman-explorer-nucleo | MAST lists CRDS reference files with each dataset (2026-12-09 16:48) — never download "all .asdf products" (GBs per dataset).
- SPEC-20261208-1848-roman-explorer-nucleo | astroquery `download_file` swallows `HTTPError` into `("ERROR", msg)` (2026-12-09 16:20) — rebuild it into `HTTPError`/`ConnectionError` so the retry sees it.
- SPEC-20261208-1848-roman-explorer-nucleo | the search cache ignores the token (2026-12-09 20:02) — after setting `MAST_API_TOKEN`, search with `refresh=True`/`--refresh` (README note).
- SPEC-20261208-1848-roman-explorer-nucleo | never set the astroquery logger to DEBUG (2026-12-09, task 6.0 review L-4) — it logs the session cookie carrying the token.
- SPEC-20261210-1711-mission-providers-mast | MAST's Hubble mission index can be empty (2026-12-10 16:43) — `search/hst/api/v0.1/search` answered `totalResults=0` to every query, even with no conditions, while `roman_wfi`/`jwst`/`hsla`/`ullyses` answered, CAOM had the data and the `hst` product list worked with CAOM `obs_id`s. 0 rows looks like "no data": probe with a bare query (`{"limit": 2, "skip_count": false}`) before blaming the criteria.
- SPEC-20261210-1711-mission-providers-mast | JWST/HST column maps came from docs (2026-12-10 17:23) — only `uv run pytest -m remote tests/remote/test_missions_live.py` confirms them against MAST (it rewrites `tests/data/<mission>_columns.json`: a diff there means MAST changed); run it by hand after astroquery/MAST changes.
- SPEC-20261210-1711-mission-providers-mast | HST datasets do not all have every level (2026-12-10 16:55) — many lack `_drc`/`_drz` (L3) or `_flc`; the level picks the file and a missing one is `MastQueryError` ("no L3 product (_drc.fits or _drz.fits)"), not an empty result; the remote test tries several datasets.
