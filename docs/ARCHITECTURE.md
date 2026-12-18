# ARCHITECTURE.md — cross-cutting region→feature map

> Target budget: ≤4,800 bytes. Read level L0.5: answers "which feature does this part of the code belong to?".
> Covers ALL the code, including what has no feature yet (mark it `(no feature)`).
> Update when a SPEC moves boundaries. Fine detail lives in `docs/features/<area>.md`.

## Region → feature map

| Region (path) | Feature (TAXONOMY) | Note (1 line) |
|---|---|---|
| src/opentelescope/archive.py | archive | MAST `roman_wfi` search (24 h cache) and download of one science file per dataset (`_cal` L2, `_coadd` L3, `_uncal` L1; file cache); retry, timeouts, error mapping |
| src/opentelescope/config.py | archive | `Settings` (cache dir, timeout, retries, TTL); `MAST_API_TOKEN` read from the environment only |
| src/opentelescope/ids.py | archive | Roman WFI dataset ID parser (`parse_id`, `DatasetId`) |
| src/opentelescope/io.py | io | `open_image` (L2/L3), `read_meta` (any level), `summary`; DO_NOT_USE mask on demand |
| src/opentelescope/_meta.py | io | placeholder-aware meta readers shared by io and convert |
| src/opentelescope/convert.py | io | ASDF → FITS (SCI/ERR/DQ) with SIP WCS and `WCSERRMX` |
| src/opentelescope/viz.py | viz | `preview` (figure, RA/Dec axes) and `save_png` (reduced PNG) |
| src/opentelescope/providers/ | archive | mission registry (available + planned), `Provider` protocol, `MastProvider` (Roman delegates to `archive`; JWST/HST reuse its client, retry, cache and `_fetch`) |
| src/opentelescope/_fits.py | io | JWST/HST FITS images into `TelescopeImage`/`ImageSummary` (SCI/ERR/DQ, DQ from WHT for combined products, astropy WCS) |
| src/opentelescope/cli.py | cli | `opentelescope` typer app: search, download, info, preview, to-fits, missions; `--mission` on search/download |
| src/opentelescope/errors.py | (shared) | package errors and warnings used by every module |
| tests/ | (all) | offline suite (synthetic ASDF in conftest, fake MAST in fakes.py); `tests/remote/` hits the real MAST and saves the `roman_wfi` column list to `tests/data/` |
| scripts/, .claude/ | (no feature) | spec-system tooling (specctl, hooks, skills) |

## Cross-cutting flows

- Multi-mission: cli `--mission` → providers.get_mission → provider (MAST: archive for Roman, generic MastMissions for JWST/HST) → io dispatches `.fits` to `_fits`.
- Main flow: cli search → archive.search (MAST) → cli download → archive.download (file cache) → io.summary / viz / convert.to_fits → FITS for DS9.
- Errors: every module raises `errors.*`; cli turns them into `error: ...` (exit 1) and warnings into `warning: ...`.
