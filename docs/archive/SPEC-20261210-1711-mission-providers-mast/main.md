# SPEC-20261210-1711: Mission providers and JWST/Hubble through MAST

**Status:** done
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-10 17:11
**Activated:** 2026-12-10 17:18
**Completed:** 2026-12-10 17:08
**Paused at:** —
**Final commit:** `984b77c`
**Keywords:** providers, mission, mast, jwst, hst, hubble, fits, phase-1.5
**Features:** archive, io, cli
**Branch:** feat/mission-providers
**Program:** multi-mission
**Workspace:** —
**Origin:** user on 2026-12-10 17:09 — "fizesse tipo fase 1.5 ou fase complementar da fase 1. A gente inclui de fato os outros lá, um James Webb [...] falar dos providers e implementar isso"; telescope list from the project chat 2026-12-10 17:08 (Roman, JWST, Hubble, TESS first; Gaia, Euclid, SDSS next; Rubin later)
**Summary:** A provider layer that lets the same search/download/open/preview/convert commands work for several telescopes, starting with JWST and Hubble through MAST, without changing Roman behavior.

## Goal

Part of phase 1.5 of OpenTelescope (the project's new name, 2026-12-10; future site opentelescope.click; package and command still `roman-explorer`/`roman` until a rename SPEC).

People who struggle with Python mostly use a handful of public archives. Roman, JWST and Hubble all live in MAST and differ only in column names, product suffixes and file format (ASDF for Roman, FITS for JWST/HST). A provider layer (one provider per archive, one mission description per telescope) lets the user keep the same few commands and just pick `--mission`, and lets later SPECs add TESS, ESA (Gaia, Euclid), SDSS and Rubin without touching the user-facing interface. The local tool is the base the phase-2 community/AWS work reuses.

## Scope

**IN:**
- `roman_explorer.providers`: `Mission` (name, title, archive, provider, status available/planned, file format, column map, level → science-suffix map), a `Provider` protocol (`search`, `download`) and a registry (`missions()`, `get_mission(name)`, `get_provider(name)`), with planned missions listed (TESS, Gaia, Euclid, SDSS, Rubin) and a clear error when one is used.
- `MastProvider`: Roman delegates to the unchanged `archive` module; JWST (`jwst`) and Hubble (`hst`) use `astroquery.mast.MastMissions` with the same retry, timeout, error mapping and 24 h search cache as Roman.
- Hubble fallback (added 2026-12-10 16:55, user's choice "CAOM as fallback (Recommended)"): when the `hst` mission search returns no rows, the same criteria are searched in the MAST Observations catalog (CAOM, `obs_collection=HST`, images, science), the rows are renamed to the `hst` columns, only classic 9-character datasets are kept, and a `CatalogFallbackWarning` says so; downloads still use the `hst` mission product list.
- Common search arguments for every MAST mission: target / ra+dec+radius, program, filter, instrument, level (L1 raw, L2 calibrated exposure, L3 combined/mosaic), limit, refresh.
- Download of one science file per dataset: JWST `_uncal`/`_cal`/`_i2d` `.fits`; HST `_raw`/`_flt`/`_drz` `.fits`.
- `io.open_image` / `io.summary` open JWST and HST FITS images (SCI/ERR/DQ, WCS from the header); missing DQ derived from WHT like Roman L3; so `preview` and `info` work for them.
- CLI: `roman missions` (table of missions and status) and `--mission` on `search`/`download` (default `roman`, so existing usage is unchanged).
- Offline tests with a fake MAST for JWST and HST and synthetic FITS files; `remote` tests that check the JWST/HST column names against the real MAST.

**OUT:**
- TESS (light curves and FFI cutouts: different data shape; SPEC-tess-light-curves).
- Non-MAST archives (ESA, SDSS, Rubin: their own SPECs).
- `to-fits` for JWST/HST (already FITS; the command says so).
- Renaming the package or the `roman` command (open question for the user).

## Invariants

- NEVER change the behavior, signatures or cache keys of `archive.search`/`archive.download` for Roman.
- ALWAYS keep the user-facing interface identical across missions: same commands, same options, `--mission` is the only switch.
- NEVER let the default test suite access the network.
- NEVER store or log the MAST token (same rule as Roman).

## Implementation

`providers/base.py` holds `Mission`, `Provider` and `MissionNotAvailable`. `providers/mast.py` builds a `MastMissions(mission=<mast name>)` client through `archive._client` (parameterized by mission name, default `roman_wfi`), runs `query_criteria` through `archive._with_retry`, caches searches under `<cache>/searches/` with the mission in the key, and downloads by filtering `get_product_list` by `file_suffix`/file name and calling `download_file`. Column maps: JWST `fileSetName`, `program`, `instrume`, `opticalElements`, `productLevel`; HST `sci_data_set_name`, `sci_pep_id`, `sci_instrume`, `sci_spec_1234` (from the astroquery and MAST notebook docs, 2026-12-10; to be confirmed by the `remote` test). `io` dispatches by extension: `.asdf` → Roman path, `.fits` → `_fits.py`. On 2026-12-10 MAST's `search/hst` API answered `totalResults=0` to every query (even with no criteria) while `roman_wfi`, `hsla` and `ullyses` answered and CAOM had the Hubble data (209 observations for program 12451); hence the CAOM fallback for missions with `Mission.caom_collection` (`_query_caom`/`_caom_to_mission` in `providers/mast.py`; `obs_id` → upper-case dataset, `proposal_id` → int, `t_min` MJD → ISO). It recovers on its own when the mission index answers again.

### Data model

| Entity | Fields / change |
|---|---|
| Mission | name, title, archive, provider, status, file_format, mast_name, columns, level_suffixes, notes |
| search result Table | + `meta["roman_explorer"]["mission"]` |
| RomanImage | unchanged fields; `meta["mission"]` set for FITS images |

<!-- Alternatives: one module per telescope copying archive.py — rejected: triples the retry/cache code. Observations (CAOM) API for every mission — rejected: Roman already uses MastMissions and its search API exposes the mission-specific columns users know. -->

## Risks

- MAST's Hubble mission index returns no rows (seen 2026-12-10) — mitigation: CAOM fallback with the same criteria; HAP-only data (no classic dataset) is not offered by the fallback.
- JWST/HST column names or product suffixes differ from the docs — mitigation: `remote` tests save the column lists to `tests/data/` as was done for Roman; maps live in one place.
- HST DQ bits differ from Roman/JWST — mitigation: default bad bits documented per mission; preview masks only non-finite pixels when unsure.
- Package name says "roman" while it serves other telescopes — mitigation: keep the name for now, ask the user before any rename.

## Success signals

- A user runs `roman search --mission jwst --target "M16" --level L3` then `roman download --mission jwst --from found.ecsv` and `roman preview` and gets a PNG, without writing Python.

## Acceptance criteria

- [x] `providers.missions()` lists Roman, JWST and Hubble as available and TESS, Gaia, Euclid, SDSS, Rubin as planned; using a planned mission raises `MissionNotAvailable` (2026-12-10 16:55, commit `821c2fb`, verify: exit 0) | verify: `uv run pytest tests/test_providers.py -k registry`
- [x] JWST and HST search map the common arguments to the mission columns, retry, cache per mission and do not change Roman cache keys (fake MAST) (2026-12-10 16:55, commit `821c2fb`, verify: exit 0) | verify: `uv run pytest tests/test_providers.py -k search`
- [x] JWST and HST download fetch only the science file of the level (fake MAST) (2026-12-10 16:55, commit `821c2fb`, verify: exit 0) | verify: `uv run pytest tests/test_providers.py -k download`
- [x] `io.open_image`/`summary` open synthetic JWST and HST FITS (with and without DQ) and `viz.save_png` renders them (2026-12-10 16:55, commit `821c2fb`, verify: exit 0) | verify: `uv run pytest tests/test_fits_io.py`
- [x] CLI `roman missions` and `--mission` on search/download work; default stays Roman (2026-12-10 16:55, commit `821c2fb`, verify: exit 0) | verify: `uv run pytest tests/test_cli.py -k mission`
- [x] An empty Hubble mission search falls back to the MAST Observations catalog with the same criteria, returns `hst` columns (classic datasets only, `limit` kept), warns, is cached, and its table downloads through the `hst` product list; JWST has no fallback (fake MAST) (2026-12-10 16:55, commit `821c2fb`, verify: exit 0) | verify: `uv run pytest tests/test_providers.py -k "fallback or caom"`
- [x] Remote tests for JWST/HST column names exist and are marked `remote` (2026-12-10 16:55, commit `821c2fb`, verify: exit 0) | verify: `uv run pytest -m remote --collect-only -q tests/remote/test_missions_live.py`
- [x] The whole offline suite, lint and types pass (2026-12-10 16:56, commit `821c2fb`, verify: exit 0) | verify: `uv run pytest && uv run ruff check . && uv run mypy src`
