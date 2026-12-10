# Journal — SPEC-20261210-1711

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-10 17:07
**Where I am:** COMPLETE — 8/8 criteria [x]; completion logged (17:07); R.7 done in features archive/io/cli; user authorized the close ("pode fechar a spec", 2026-12-10 17:02)
**Next step:** `specctl close` (digest, archive, claim removal), then the git finalization menu with the user
**Last decision:** CAOM fallback for an empty HST mission search (LOG 16:55)
**Current blocker:** none
**On resume, read:** digest.md (after close) + LOG entries 16:55, 17:07

### Phases
| # | Description | Status | Updated |
|---|---|---|---|
| 1 | Providers, MastProvider, FITS io, CLI, offline tests | done | 2026-12-10 16:43 |
| 2 | Live MAST confirmation (remote tests) | done | 2026-12-10 16:55 |
| 3 | HST CAOM fallback + live e2e | done | 2026-12-10 16:55 |

### Confirmed facts / Likely inferences / Open questions
<!-- anti-hallucination by structure: separate what is KNOWN (verified in code/tests) from what is a GUESS (inferred) from what is OPEN. Never treat an inference as a fact. -->
- fact: MAST `search/hst` API returns totalResults=0 for every query (2026-12-10); other missions answer; CAOM has the HST data; HST mission product list works.
- fact: JWST L3 and HST L2/L3 datasets found by search list their science files live (remote test).
- fact: Roman `archive` change is only an extra `mission` arg with default `roman_wfi`; Roman cache keys unchanged.
- inference: the HST index outage may be temporary; the fallback steps aside when it answers again.
- question: none open.

### Key user answers
- 2026-12-10 16:46 — HST fix: "CAOM as fallback (Recommended)".

### Failed attempts

### Files touched
- src/roman_explorer/providers/{base,registry,mast}.py, src/roman_explorer/errors.py
- tests/test_providers.py, tests/remote/test_missions_live.py, tests/data/{jwst,hst}_columns.json

### Where I stopped

### Sessions (max 5 lines + 1 aggregate)

## LOG (append-only — NEVER edit old entries)
<!-- types: activation discovery decision attempt blocker unblock refactor note completion | new entry: specctl log -->

## 2026-12-10 17:18 — [activation] SPEC activated (branch feat/mission-providers, base main)

## 2026-12-10 17:23 — [decision] Provider layer over the existing archive module

Roman keeps going through `archive` unchanged (same signatures and cache keys); JWST/HST reuse `archive._client` (now parameterized by MAST mission), `_with_retry`, `_socket_timeout`, the search cache helpers and `_fetch`. Column maps for JWST/HST come from the astroquery Mission Searches docs and the MAST JWST metadata notebook (2026-12-10); MAST was not reachable from the session (proxy 403), so `tests/remote/test_missions_live.py` must be run by hand to confirm them. HST: no level column, the level only picks the file (_raw / _flc>_flt / _drc>_drz); DQ bits differ per instrument, so only non-finite and zero-weight pixels are masked by default. Planned missions raise MissionNotAvailable (CLI exit 1). Project renamed OpenTelescope in the README by the user (2026-12-10 17:19); package/command names unchanged.
⎿ commit 27e7ad3+dirty · 10 files changed, 220 insertions(+), 104 deletions(-)

## 2026-12-10 17:23 — [note] verify: 7/7 criteria passed (commit `27e7ad3`)

- PASS: `providers.missions()` lists Roman, JWST and Hubble as avai…
- PASS: JWST and HST search map the common arguments to the mission…
- PASS: JWST and HST download fetch only the science file of the le…
- PASS: `io.open_image`/`summary` open synthetic JWST and HST FITS …
- PASS: CLI `roman missions` and `--mission` on search/download wor…
- PASS: Remote tests for JWST/HST column names exist and are marked…
- PASS: The whole offline suite, lint and types pass | verify: `uv …

## 2026-12-10 16:43 — [discovery] Live MAST run: JWST passes, HST search returns 0 rows

MAST reachable from this session. `uv run pytest -m remote tests/remote/test_missions_live.py`: 3 passed, 1 failed. JWST/HST column names exist; JWST real search (program 1345, L3) returns rows. HST `test_real_search` (program 12451) returns 0 rows. Probing astroquery 0.4.12 `MastMissions(mission="hst")` directly also returns 0 rows for `sci_pep_id`, `sci_instrume="WFC3"`, `object_names="M51"` + 3 arcmin and `query_region` at M51 with 10 arcmin: the empty result does not come from our criteria (e.g. `sci_obs_type`). Cause not diagnosed (MAST HST search service or astroquery). Fake-MAST criteria still pass; the HST half of the success signal is unverified. Also found: criteria evidence cites `27e7ad3` (docs commit, dirty) instead of the implementation commit `735c3a7`. Decision on HST (fix now / new SPEC / accept gap) is pending with the user (R.6.2).
⎿ commit 735c3a7

## 2026-12-10 16:55 — [decision] Hubble: CAOM fallback when the HST mission index is empty

User chose "CAOM as fallback (Recommended)" (2026-12-10 16:46) after the diagnosis: MAST `search/hst` API answers totalResults=0 to every query (even no conditions) while roman_wfi/hsla/ullyses/jwst answer and CAOM has the Hubble data; the HST mission product list still works with CAOM obs_ids. Implemented: `Mission.caom_collection/caom_columns/caom_dataset_pattern` (set for hst), `_query_caom`/`_caom_to_mission` in providers/mast.py (same criteria, pagesize = 3 x limit, classic 9-char datasets only, obs_id upper, proposal_id int, t_min MJD → ISO, retry via archive._with_retry), `CatalogFallbackWarning`, `meta["roman_explorer"]["source"]` = mission|caom. 8 offline tests (fake CAOM); remote test now also checks the science file is listed (JWST L3, HST L2/L3). Results: offline 388 passed, ruff/format/mypy clean; remote 7 passed; CLI search → download → info → preview of HST WFC3/IR M51 works (evidence/hst-fallback-live.md). main.md: IN/Implementation/Risks updated and criterion 6 added.
⎿ commit 735c3a7+dirty · 8 files changed, 338 insertions(+), 13 deletions(-)

## 2026-12-10 16:56 — [note] verify: 8/8 criteria passed (commit `821c2fb`)

- PASS: `providers.missions()` lists Roman, JWST and Hubble as avai…
- PASS: JWST and HST search map the common arguments to the mission…
- PASS: JWST and HST download fetch only the science file of the le…
- PASS: `io.open_image`/`summary` open synthetic JWST and HST FITS …
- PASS: CLI `roman missions` and `--mission` on search/download wor…
- PASS: An empty Hubble mission search falls back to the MAST Obser…
- PASS: Remote tests for JWST/HST column names exist and are marked…
- PASS: The whole offline suite, lint and types pass (2026-12-10 17…

## 2026-12-10 17:01 — [note] User verified offline, remote and CLI end to end on their machine

User ran the three test levels on their own machine (no code changed since 821c2fb): offline `uv run pytest` 388 passed (+ `-k "fallback or caom"` 8 passed); `uv run pytest -m remote tests/remote/test_missions_live.py` 7 passed in 64 s, with astroquery NoResultsWarning on the 3 HST tests (MAST HST index still empty from their network too: fallback in use); CLI search → download → info → preview gave the same dataset IEJK54010, file iejk54afq_flt.fits (16.6 MB) and info values as evidence/hst-fallback-live.md. Out-of-scope nits seen (not in this SPEC, user not yet asked to schedule): "1 rows" plural, duplicate astroquery "Downloading URL" line, matplotlib set_bad PendingDeprecation in viz.py. Manual test left found.ecsv, hst-files/, m51.png at the repo root: user told to remove them.
⎿ commit 984b77c

## 2026-12-10 17:07 — [completion] Mission providers with JWST and Hubble through MAST delivered

Delivered: `roman_explorer.providers` (Mission, Provider protocol, registry with Roman/JWST/Hubble available and TESS/Gaia/Euclid/SDSS/Rubin planned), `MastProvider` (Roman via unchanged `archive`; JWST/HST via MastMissions with shared retry/cache/download; HST CAOM fallback when the mission index is empty), JWST/HST FITS reading in `io` (info/preview work), CLI `roman missions` and `--mission`. Criteria 8/8 [x] stamped on `821c2fb` (verify exit 0). Offline 388 passed, ruff/format/mypy clean; remote 7 passed; HST CLI e2e verified by the agent and by the user on their machine (LOG 17:01, evidence/hst-fallback-live.md). Commits: 735c3a7 (feature), 821c2fb (HST fallback), 984b77c (stamps). R.7: Completed + current state in features archive/io/cli; DECs provider-layer-over-archive, hst-caom-fallback, fits-dispatch-by-extension; 4 gotchas (user-approved 2026-12-10 17:04). Out-of-scope nits noted, not scheduled: "1 rows" plural, duplicate astroquery "Downloading URL" line, matplotlib set_bad deprecation in viz.py.
⎿ commit 984b77c+dirty · 4 files changed, 30 insertions(+), 6 deletions(-)
