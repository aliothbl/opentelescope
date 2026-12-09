# Task 6.0: `archive.search` — MastMissions, retry, 24 h cache, token

<critical>Read prd.md and techspec.md in this folder; without that reading the task is invalid</critical>

## Overview

Search Roman observations in MAST with combinable filters, tolerant to transient failures and with a 24 h cache, using credentials from the environment only. The whole task is tested against a fake MAST, without network.

<skills>
### Standard Skills Compliance

- `sdd-run-task` / `sdd-task-reviewer`.
- `astroquery.mast.MastMissions` 0.4.12 (`query_criteria`, `query_region`, `mast_token`) confirmed in the techspec.
</skills>

<requirements>
- FR-1: search by target, coordinates + radius, program, filter and level, combinable; returns a `Table`.
- FR-3: retry with exponential backoff (2–60 s, up to 5 attempts, configurable time limit) on timeout, connection error, 5xx and 429; 4xx fails immediately; `MastUnavailable` when exhausted; WARNING on each new attempt.
- FR-4: an identical search less than 24 h old does not query MAST; `refresh=True` forces it.
- FR-5: `MAST_API_TOKEN` from the environment only, passed as `mast_token`; never on disk, in logs or in output; 401/403 become `AuthRequired` with guidance.
</requirements>

## Subtasks

- [x] 6.1 `_client(settings)`: creates `MastMissions(mission="roman_wfi", mast_token=...)` and applies `conf.timeout`; single injection point for the tests. (2026-12-09 12:35, commit `a2ecdbd`)
- [x] 6.2 `_COLUMNS`: logical→Roman column map (program, filter, level, dataset id), with provisional values marked `# validate in the remote test (task 9.0)`; a column missing from the response raises an error that lists the available columns. (2026-12-09 12:35, commit `a2ecdbd`)
- [x] 6.3 `search`: validates the arguments (target **or** coordinates, level ∈ L1/L2/L3), translates to `query_criteria`/`query_region` and returns the `Table`. (2026-12-09 12:35, commit `a2ecdbd`)
- [x] 6.4 Search cache (`_search_cache`): sha256 key of the normalized parameters, ECSV with `created_at`, TTL from `settings.search_ttl` and an injectable clock. (2026-12-09 12:35, commit `a2ecdbd`)
- [x] 6.5 `_retry` (tenacity) with `_is_transient`, `before_sleep` with logging and configurable `wait` (zeroed in tests). (2026-12-09 12:35, commit `a2ecdbd`)
- [x] 6.6 Fake MAST in `tests/fakes.py` (recording calls, with programmable errors) and tests `tests/test_archive.py` for the techspec search scenarios: filters, cache hit/expired/refresh, transient then success, exhausted, 404 without retry, 401 → `AuthRequired`, token absent from `caplog` and from the cache files. (2026-12-09 12:35, commit `a2ecdbd`)

## Implementation Details

See techspec.md: "Integration Points" → MAST, Authentication and Retry; "Data Models" → On-disk cache; "Key Decisions" (ECSV + hash; astroquery cache rejected).

## Success Criteria

- The search tests in `tests/test_archive.py` pass without network (the `archive` criterion in main.md closes together with task 7.0).
- `grep` for the fake token value in `caplog.text` and in the cache directory finds nothing.

## Task Tests

- [x] Unit tests (`test_archive.py`, search part) (2026-12-09 12:35, commit `a2ecdbd`)
- [x] Integration tests: `search` twice with the same `Settings` (real cache in `tmp_path`) → 1 call to the fake MAST (2026-12-09 12:35, commit `a2ecdbd`)
- [ ] E2E: the real search is in the `remote` test (task 9.0)

<critical>ALWAYS CREATE AND RUN THE TASK TESTS BEFORE CONSIDERING IT DONE</critical>

## Relevant Files

- `src/roman_explorer/archive.py`, `src/roman_explorer/config.py`, `src/roman_explorer/errors.py`
- `tests/fakes.py`, `tests/test_archive.py`
