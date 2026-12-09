# Review: Task 06 - `archive.search` — MastMissions, retry, 24 h cache, token

**Reviewer:** AI Code Reviewer
**Date:** 2026-12-09
**Task file:** 06_task.md
**Review cycle:** 2/3
**Status:** APPROVED WITH OBSERVATIONS

## Summary

Cycle 2 checks the fixes for the cycle-1 findings, which are uncommitted in the working tree. The decisions are in the journal entry "2026-12-09 12:11 — task 6.0 cycle-1 fixes". All cycle-1 findings are resolved or have a recorded decision.

Unit tests alone could not show this, so the review also ran an end-to-end probe. The probe used the real `astroquery.mast.MastMissions` 0.4.12 with the network stubbed at the transport layer: `HTTPAdapter.send` and `astroquery.mast.utils._simple_request` were patched. Throwaway script: `/tmp/claude-1001/s/340205800679/scratchpad/e2e.py`, `e2e2.py`. Results:

| Scenario (real client) | Result |
|---|---|
| 200 with valid body | `Table` with 1 row; adapter received `timeout=12.5` (= `Settings.timeout`) |
| HTTP 500 on the search request | 3 attempts → `MastUnavailable (HTTP 500)` (the hook runs before astroquery turns the 500 into `InvalidQueryError`) |
| HTTP 429 | 3 attempts → `MastUnavailable (HTTP 429)` |
| HTTP 400 | 1 attempt → `MastQueryError` with the astroquery message |
| `ReadTimeout` from the socket | 3 attempts → `MastUnavailable (ReadTimeout: ...)` |
| column_list 503 / 404 / 401 | astroquery wraps every `RequestException` as builtin `ConnectionError`, so all three are retried → `MastUnavailable` |
| column_list answers 200 with an HTML body | **raw `TypeError`** (astroquery bug, see M-4) |

The remaining findings are Medium and Low. They come from the edges of astroquery: requests that do not use the client session, and malformed responses. None of them blocks the task.

Gates: `uv run pytest` 242 passed · `uv run mypy src` clean · `uv run ruff check . && uv run ruff format --check .` clean.

## Status of the cycle-1 findings

| Finding | Status | Evidence |
|---|---|---|
| C-1 timeout ignored / astroquery `TimeoutError` not retried | ✅ Resolved | `archive.py:149-170`: the client is built inside `set_temp`; `_TimeoutAdapter` applies a socket timeout; `AstroqueryTimeout` is in `_is_transient` (`:268`). Probe: the adapter received `timeout=12.5`; `ReadTimeout` and HTTP 500 were retried. Tests: `TestRealClient`, `test_fake_client_built_with_the_timeout`, `test_astroquery_timeout_*`. Gap outside the session: M-3. |
| H-1 `LoginError`/`InvalidQueryError`/`ResolverError` not mapped | ✅ Resolved | `archive.py:249-257`; `FakeMast.init_error` covers `LoginError` raised by the constructor. HTTP 500 is still retried (FR-3 unchanged) because of the `_raise_server_error` hook, which the probe confirmed. |
| M-1 `_client` ignored `settings` | ✅ Resolved | Timeout, adapter and hook are all set up in `_client`. |
| M-2 injection point | ✅ Decision recorded | Journal 12:11: patch `archive.MastMissions`. |
| L-1 naive `created_at` | ✅ Resolved | `archive.py:384` is inside the `try`; `test_naive_cache_timestamp_is_ignored`. |
| L-2 search with no filters | ✅ Decision recorded | `limit` caps the result; task 8.0 can require a filter. This was an optional suggestion, not a scope reduction. |
| L-3 astroquery message in errors | ✅ Resolved | `_describe` (`:294-300`) and the `InvalidQueryError` mapping pass the message through. |

## Files Reviewed

| File | Status | Findings |
|------|--------|----------|
| src/roman_explorer/archive.py | ⚠️ Issues | 2 M, 3 L |
| src/roman_explorer/errors.py | ⚠️ Issues | 1 L (shared) |
| tests/fakes.py | ✅ OK | 0 |
| tests/test_archive.py | ⚠️ Issues | 1 M |
| pyproject.toml | ✅ OK | 0 |
| uv.lock | ✅ OK | 0 |

## Findings

### 🔴 Critical

No critical findings.

### 🟠 High

No high findings.

### 🟡 Medium

**M-3. Three MAST requests per search still have no socket timeout, so FR-3's time limit does not cover them.** `archive.py:149-170` (`_client`).
The adapter only covers requests sent through `client._session`. Three requests in a search bypass it or happen before it is mounted:
- `MastMissions.get_column_list()` (missions.py:1415) and `utils.resolve_object` (utils.py:239, used when `target` is set) call `utils._simple_request`. That function uses `requests.get(...)` with **no** `timeout` (utils.py:86). `_client` builds a new client on every attempt, so the column list is fetched again on every search that is not served from cache. A stalled connection to `/search/util/api/v0.1/column_list` or `mastresolver.stsci.edu` blocks forever. `stop_after_delay` does not interrupt a call that is blocked.
- With `MAST_API_TOKEN` set, `MastAuth.login` → `session_info` (auth.py:111) runs **inside the constructor**, before the adapter and the hook are mounted. That request has no timeout, and a 5xx with an HTML body ends in a raw `requests.JSONDecodeError` (see M-4).

The token login can be fixed locally, because astroquery exposes `login`:
```python
with mast_conf.set_temp("timeout", math.ceil(settings.timeout)):
    client = MastMissions(mission=MISSION)          # no request at construction
session = client._session
... mount _TimeoutAdapter + _raise_server_error ...
if token is not None:
    client.login(token=token)                       # /whoami now has a timeout + 5xx -> HTTPError
```
`LoginError` would still map to `AuthRequired`, because the call happens inside `_with_retry`. Update `FakeMast` (add a `login` that records the token and can raise) and `test_token_reaches_the_client` to match.

The `_simple_request` calls are a limitation of astroquery 0.4.12. The only fixes are global ones, such as `socket.setdefaulttimeout` or patching `astroquery.mast.utils`, and they are not clearly worth it. **Accepting this gap narrows FR-3, so per R.6.2 only the user can decide it.** Log the decision with the user's quote, or open a follow-up, for example an upstream issue or reusing one client per process so the column list is fetched once.

**M-4. A malformed MAST response escapes the error hierarchy.** `archive.py:220-221` (`_query`) and `:224-257` (`_with_retry`).
Each of these escapes without becoming a `RomanExplorerError`:
- column_list answers 200 with a non-JSON body, such as a maintenance page or a proxy error. astroquery 0.4.12 re-raises `JSONDecodeError(msg)` with the wrong arguments (missions.py:1426-1428), so the user gets a raw **`TypeError: JSONDecodeError.__init__() missing 2 required positional arguments`**. Reproduced in the probe.
- the search answers 200 with a non-JSON body: `ServiceAPI._parse_result` → `response.json()` raises `requests.JSONDecodeError`, which is a `ValueError` subclass. The CLI in task 8.0 may present it as an argument error.
- the search answers 200 without `info`/`results`: `_json_to_table` raises `KeyError("Missing required key(s) ...")`.
- `get_column_list` wraps any other failure as `RuntimeError`.

The CLI requires a readable message without a traceback, and `UnexpectedMastResponse` already exists for these cases. Catch the exceptions **only around `client.query_criteria(...)`** in `_query`, so programming errors in our own code still propagate:
```python
try:
    result = client.query_criteria(limit=params["limit"], **position, **criteria)
except (json.JSONDecodeError, KeyError, TypeError, RuntimeError) as exc:  # requests.JSONDecodeError ⊂ json's
    raise UnexpectedMastResponse(f"MAST returned an unexpected answer ({_describe(exc)})") from exc
```
Narrowing `TypeError` and `KeyError` is a judgement call. They can only come from astroquery here, but `test_unexpected_exception_propagates` (KeyError from the fake) would have to raise another type, such as `ZeroDivisionError`. If the decision is to let them propagate, log it.

**M-5. The core of the C-1 fix is tested piece by piece, never as a whole.** `tests/test_archive.py:347-380`.
`TestRealClient` checks that the hook is registered and calls `_raise_server_error(response)` directly. No test sends a request through the real client session. Nothing would catch a regression in the order "our hook raises before `ServiceAPI._request` turns the 500 into `InvalidQueryError`". The same goes for the adapter being bypassed, for example if astroquery started passing an explicit `timeout` or replaced the session. The probe in this review shows a cheap offline test. Monkeypatch `requests.adapters.HTTPAdapter.send` to return a canned `Response` (500, then 200 with `{"info": [...], "results": [...]}`) and `astroquery.mast.utils._simple_request` to return a column list, then assert 2 attempts plus the `timeout` the adapter received. One parametrized test covers 500/429/400/`ReadTimeout`.

### 🟢 Low

**L-4. astroquery's own response hook can log the token.** `BaseQuery._response_hook` (astroquery/query.py:255-268) logs every request's headers at DEBUG, and these include `Cookie: mast_token=...` after login. It does this on the `astroquery` logger, an `AstropyLogger` at INFO with `propagate=True`. Nothing in this task enables that level, so FR-5 holds today. Task 8.0 (`--verbose`) must not raise the `astroquery` or `astropy` logger to DEBUG. Recording this in the `archive` feature notes would avoid that.

**L-5. Duplicated Raises entry and outdated `MastQueryError` docstring.** `archive.py:114-115` lists `AuthRequired` twice, so merge them into one entry ("HTTP 401/403 or a rejected `MAST_API_TOKEN`"). `errors.py` describes `MastQueryError` as "HTTP 4xx other than 401/403", but it now also covers invalid criteria and unresolved targets.

**L-6. 4xx responses on column_list are reported as unavailability.** astroquery turns every `RequestException` from `get_column_list` into builtin `ConnectionError`. A 404 or 401 there is therefore retried and ends as `MastUnavailable` instead of `MastQueryError`. This is unlikely, because the endpoint is public and fixed, and it cannot be fixed without parsing astroquery's message. Treat it as information only.

## ✅ Positive Highlights

- The fix follows how astroquery actually behaves, not just the cycle-1 suggestion. Using a response hook to retry HTTP 500 is a good solution: FR-3 stays as written and no scope change was needed.
- `_TimeoutAdapter` respects an explicit `timeout` and only fills in a missing one, and that has its own test.
- The fake now behaves more like the real client: it reads `conf.timeout` in its constructor and raises `LoginError` from the constructor. `TestRealClient` checks `_client` against the real class without any network.
- Error messages now pass the astroquery detail through, for example "Column 'opt_elem' not found", and they still never contain the token. `test_rejected_token` checks this.
- Every decision (HTTP 500 handling, injection point, the L-2 suggestion that was not adopted) was logged in the journal before review.

## Standards Compliance

Standards source: CLAUDE.md (English code/messages, commands from the manifest), techspec.md (Integration Points / Data Models / Monitoring), `[tool.ruff]`/mypy config in `pyproject.toml`, style of the existing modules (`io`, `viz`, `convert`).

| Standard | Status |
|----------|--------|
| Project code conventions | ✅ |
| Lint / format | ✅ |
| Project language/runtime (Python 3.11, typed, mypy clean) | ✅ |
| Error hierarchy (`RomanExplorerError` for expected failures) | ⚠️ (astroquery exceptions ✅; malformed responses, M-4) |
| Techspec: retry/timeout (FR-3) | ⚠️ (search request ✅ verified; column_list/resolver/login without socket timeout, M-3) |
| Techspec: auth (FR-5) | ✅ (rejected token → `AuthRequired`; L-4 is a note for 8.0) |
| Techspec: cache (FR-4) | ✅ |
| Logging levels (WARNING retry, INFO cache hit, DEBUG params, no token) | ✅ |
| Tests | ⚠️ (broad; the hook→astroquery wiring has no end-to-end test, M-5) |

## Recommendations

1. M-3: build the client without a token, mount the adapter and hook, then call `client.login(token=token)`. **Ask the user** (R.6.2) whether to accept that `column_list` and the resolver have no socket timeout under astroquery 0.4.12, or to open a follow-up.
2. M-4: map JSON, schema and astroquery-bug failures from `query_criteria` to `UnexpectedMastResponse`, or log why they are left out.
3. M-5: add one transport-level test, with `HTTPAdapter.send` and `utils._simple_request` stubbed, for 500/429/400/`ReadTimeout`.
4. L-4: record the warning about astroquery DEBUG logging for task 8.0.
5. L-5: tidy the docstrings.

## Verdict

**APPROVED WITH OBSERVATIONS.** C-1 and H-1 are resolved, and an end-to-end probe against the real astroquery 0.4.12 client confirmed it: the configured socket timeout reaches the transport, HTTP 500/429 and socket timeouts are retried, and HTTP 400, an invalid query, an unknown target and a rejected token map to package errors. No Critical or High findings remain. M-3 to M-5 are worth fixing before task 7.0 reuses `_client`. M-3 includes a possible FR-3 narrowing that only the user can accept.
