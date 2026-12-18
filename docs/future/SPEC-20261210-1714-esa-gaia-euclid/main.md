# SPEC-20261210-1714: ESA provider for Gaia catalogs and Euclid images

**Status:** draft
**Size:** L
**Owner:** @aliothbl
**Created:** 2026-12-10 17:14
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** esa, gaia, euclid, tap, astroquery.gaia, astroquery.esa.euclid, phase-1.5
**Features:** archive, io, cli
**Branch:** —
**Program:** multi-mission
**Workspace:** —
**Origin:** user on 2026-12-10 17:09 — "fizesse tipo fase 1.5 ou fase complementar da fase 1. A gente inclui de fato os outros lá, um James Webb [...] falar dos providers e implementar isso"; telescope list from the project chat 2026-12-10 17:08 (Roman, JWST, Hubble, TESS first; Gaia, Euclid, SDSS next; Rubin later)
**Summary:** A second provider, for the ESA archives: Gaia catalog queries (cone search to a table) and Euclid image search and download, behind the same commands.

## Goal

Part of phase 1.5 of OpenTelescope (the project's new name, 2026-12-10; future site opentelescope.click; package and command `opentelescope` since SPEC-20261218-1652-rename-opentelescope).

Gaia is the most used star catalog (positions, distances, motions) and Euclid is the natural wide-field companion of Roman. Both are in ESA archives with TAP/ADQL interfaces, so they need a new provider, but users should keep the same commands.

## Scope

**IN:**
- `EsaProvider` with `gaia` (cone search around a target or coordinates, a curated column set, result as a table / CSV / ECSV) and `euclid` (search of the public Q1/DR1 images by target or coordinates, download of the calibrated FITS).
- `opentelescope search --mission gaia --target "Pleiades" --radius 30arcmin -o stars.csv`.
- Euclid images open in `info`/`preview` (FITS path from SPEC-mission-providers-mast).

**OUT:**
- Arbitrary ADQL editing in the CLI (Python users can use astroquery directly).
- Euclid spectra.

## Invariants

- ALWAYS keep the same command set; catalogs return a table, never an image.
- NEVER let the default test suite access the network.

## Implementation

`astroquery.gaia.Gaia` (async jobs for large cones, row limit) and `astroquery.esa.euclid.Euclid`. Retry/timeout policy shared with MAST through a small common helper extracted from `archive`.

### Data model

| Entity | Fields / change |
|---|---|
| Catalog result | Table with ra, dec, parallax, pm, magnitudes + meta (mission, query) |

## Risks

- ESA TAP services have row limits and queue times — mitigation: default limit and a clear warning, as for MAST.

## Success signals

- A user gets a CSV of Gaia stars around a cluster and an Euclid PNG of the same field with no Python.

## Acceptance criteria

- [ ] Gaia cone search maps arguments and limits rows (fake TAP) | verify: `uv run pytest tests/test_esa.py -k gaia`
- [ ] Euclid search and download (fake archive) | verify: `uv run pytest tests/test_esa.py -k euclid`
- [ ] `remote` tests against the real ESA services exist | verify: `uv run pytest -m remote --collect-only -q tests/remote/test_esa_live.py`
