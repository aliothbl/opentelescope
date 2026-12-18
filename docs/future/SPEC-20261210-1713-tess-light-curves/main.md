# SPEC-20261210-1713: TESS light curves and cutouts through MAST

**Status:** draft
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-10 17:13
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** tess, light-curve, ffi, tesscut, exoplanets, phase-1.5
**Features:** archive, io, viz, cli
**Branch:** —
**Program:** multi-mission
**Workspace:** —
**Origin:** user on 2026-12-10 17:09 — "fizesse tipo fase 1.5 ou fase complementar da fase 1. A gente inclui de fato os outros lá, um James Webb [...] falar dos providers e implementar isso"; telescope list from the project chat 2026-12-10 17:08 (Roman, JWST, Hubble, TESS first; Gaia, Euclid, SDSS next; Rubin later)
**Summary:** Add TESS to the MAST provider: search and download light curves and target pixel files, plot a light curve, and cut a small image from the full-frame images.

## Goal

Part of phase 1.5 of OpenTelescope (the project's new name, 2026-12-10; future site opentelescope.click; package and command `opentelescope` since SPEC-20261218-1652-rename-opentelescope).

TESS is one of the most used public datasets for beginners (exoplanet transits, variable stars), but its main product is a time series, not an image. This SPEC adds TESS to the provider layer with the same commands plus a light-curve plot.

## Scope

**IN:**
- `tess` mission in the registry becomes available; search by target/coordinates/sector; download of `_lc.fits` (light curve) and `_tp.fits` (target pixel file).
- `io.open_light_curve` (time, flux, flux error, quality) and `viz.plot_light_curve` (PNG).
- Cutouts from full-frame images through TESSCut (`astroquery.mast.Tesscut`) as FITS.
- CLI: `roman lightcurve FILE -o out.png`, `roman cutout --mission tess --target ... --size 10`.

**OUT:**
- Transit fitting, period search (users can use lightkurve for that; link it in the docs).

## Invariants

- ALWAYS reuse the MAST provider's retry, timeout and cache.
- NEVER let the default test suite access the network.

## Implementation

Extend `MastProvider` with the TESS column map (confirmed by a `remote` test first) and add a light-curve reader with astropy `Table.read(format="fits")`. TESSCut through astroquery.

### Data model

| Entity | Fields / change |
|---|---|
| LightCurve | time (BTJD), flux, flux_err, quality, meta |

## Risks

- TESS products in MAST Missions search differ from SPOC naming — mitigation: confirm with a `remote` test before coding the map.

## Success signals

- A user plots the light curve of a known planet host (e.g. "Pi Mensae") in three commands.

## Acceptance criteria

- [ ] TESS search and download of `_lc.fits` work on a fake MAST | verify: `uv run pytest tests/test_tess.py -k "search or download"`
- [ ] `open_light_curve` and `plot_light_curve` work on a synthetic light curve | verify: `uv run pytest tests/test_tess.py -k light_curve`
- [ ] `roman lightcurve` and `roman cutout` work on fixtures | verify: `uv run pytest tests/test_cli.py -k "lightcurve or cutout"`
