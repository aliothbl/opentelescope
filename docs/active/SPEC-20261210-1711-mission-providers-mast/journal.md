# Journal — SPEC-20261210-1711

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-10 17:23
**Where I am:** start — nothing done yet
**Next step:** <first concrete step>
**Last decision:** —
**Current blocker:** none
**On resume, read:** this SPEC's main.md

### Phases
| # | Description | Status | Updated |
|---|---|---|---|
| 1 | <phase> | pending | 2026-12-10 17:18 |

### Confirmed facts / Likely inferences / Open questions
<!-- anti-hallucination by structure: separate what is KNOWN (verified in code/tests) from what is a GUESS (inferred) from what is OPEN. Never treat an inference as a fact. -->
- fact:
- inference:
- question:

### Key user answers

### Failed attempts

### Files touched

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
