# SPEC-20261210-1715: SDSS provider for spectra and images

**Status:** draft
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-10 17:15
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** sdss, spectra, astroquery.sdss, teaching, phase-1.5
**Features:** archive, io, viz, cli
**Branch:** —
**Program:** multi-mission
**Workspace:** —
**Origin:** user on 2026-12-10 17:09 — "fizesse tipo fase 1.5 ou fase complementar da fase 1. A gente inclui de fato os outros lá, um James Webb [...] falar dos providers e implementar isso"; telescope list from the project chat 2026-12-10 17:08 (Roman, JWST, Hubble, TESS first; Gaia, Euclid, SDSS next; Rubin later)
**Summary:** A provider for SDSS, widely used in teaching: search by target or coordinates, download images and spectra, and plot a spectrum.

## Goal

Part of phase 1.5 of OpenTelescope (the project's new name, 2026-12-10; future site opentelescope.click; package and command `opentelescope` since SPEC-20261218-1652-rename-opentelescope).

SDSS is the classic dataset of astronomy courses (galaxy spectra, colors). Adding it gives teachers and students the same simple commands they use for Roman, JWST and Hubble.

## Scope

**IN:**
- `SdssProvider` via `astroquery.sdss`: search of photometric objects and spectra around a target/coordinates, download of frame images and spectra (FITS).
- `io.open_spectrum` and `viz.plot_spectrum` (wavelength vs flux PNG).
- Spectroscopy here is reading and plotting only (no fitting).

**OUT:**
- Spectral fitting, redshift measurement.

## Invariants

- ALWAYS keep the same commands; spectra get their own `plot` output.
- NEVER let the default test suite access the network.

## Implementation

astroquery.sdss (`query_region`, `get_images`, `get_spectra`) with the shared retry helper.

### Data model

| Entity | Fields / change |
|---|---|
| Spectrum | wavelength, flux, ivar, meta |

## Risks

- The project scope said "spectroscopy out of scope" for the Roman core — mitigation: only read and plot, confirmed with the user before activation.

## Success signals

- A student plots a galaxy spectrum from a name in two commands.

## Acceptance criteria

- [ ] SDSS search and download (fake service) | verify: `uv run pytest tests/test_sdss.py -k "search or download"`
- [ ] `open_spectrum`/`plot_spectrum` on a synthetic spectrum | verify: `uv run pytest tests/test_sdss.py -k spectrum`
