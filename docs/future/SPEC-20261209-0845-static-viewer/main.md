# SPEC-20261209-0845: Static web viewer with zoom and name search

**Status:** draft
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-09 08:45
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** viewer, deep-zoom, dzi, tiles, openseadragon, aladin-lite, github-pages, phase-2, stage-d
**Features:** docs
**Branch:** —
**Program:** roman-community
**Workspace:** —
**Origin:** user on 2026-12-09 07:30 — phase-2 doc "Spec fase 2: Roman para a comunidade" (2026-12-09, @Alioth), "Etapa D"
**Summary:** A serverless page on GitHub Pages where a visitor searches an object by name and explores its gallery image with zoom and sky coordinates under the mouse.

## Goal

Let people explore Roman images in the browser, with no server, using only what the gallery already produced.

## Scope

**IN:**
- The gallery also generates a Deep Zoom (DZI) tile pyramid for featured images.
- The browser loads `gallery.json` and searches by target name locally.
- Zoom with OpenSeadragon (or Aladin Lite, which already overlays sky coordinates).
- Sky coordinates (RA/Dec) shown under the mouse pointer.
- Within the GitHub Pages limits set by SPEC-20261209-0845-auto-gallery (tiles count toward the 1 GB).

**OUT:**
- Searching and processing arbitrary targets on demand (needs a server: SPEC-20261209-0845-aws-on-demand).
- Showing images the gallery has not processed (known limitation).

## Invariants

- NEVER require a backend: the page works as static files on GitHub Pages.

## Implementation

Tiles generated in the gallery job (e.g. `pyvips` dzsave or a Python DZI writer) for featured entries; `gallery.json` gains the tile path and the WCS parameters needed to convert pixel → RA/Dec in the browser (FITS-WCS/SIP header subset), or Aladin Lite with a HiPS/image overlay.

### Data model

| Entity | Fields / change |
|---|---|
| `gallery.json` entry | + featured, + dzi path, + WCS header subset for pixel→sky |

## Risks

- Pixel → sky conversion in the browser needs the WCS (gwcs is Python-only) — mitigation: ship the SIP approximation the core already computes for FITS, or use Aladin Lite.
- Tiles inflate the Pages size — mitigation: tiles only for featured images, counted in the gallery's 1 GB check.

## Success signals

- Searching "M31" on the page shows the image with zoom and coordinates under the mouse.

## Acceptance criteria

- [ ] The gallery job writes a DZI pyramid for featured images and records it in `gallery.json` (offline fixtures) | verify: `uv run pytest tests/test_gallery.py -k dzi`
- [ ] The viewer page searches `gallery.json` by target name in the browser, with no server request other than static files | verify: `npx --yes playwright test tests/viewer`
- [ ] Searching "M31" on the published page shows the image with zoom and RA/Dec under the mouse | evidence: manual @aliothbl
