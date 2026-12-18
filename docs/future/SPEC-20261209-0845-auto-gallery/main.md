# SPEC-20261209-0845: Automatic gallery — scheduled GitHub Actions job publishing to GitHub Pages

**Status:** draft
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-09 08:45
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** gallery, cron, github-actions, github-pages, deploy-pages, gallery.json, thumbnails, phase-2, stage-c
**Features:** docs
**Branch:** —
**Program:** roman-community
**Workspace:** —
**Origin:** user on 2026-12-09 07:30 — phase-2 doc "Spec fase 2: Roman para a comunidade" (2026-12-09, @Alioth), "Etapa C"
**Summary:** A daily scheduled workflow finds new Roman observations, renders web PNGs and thumbnails with opentelescope, and publishes a static gallery on GitHub Pages at zero cost.

## Goal

Show new Roman images to the public automatically, at zero cost in a public repository, without any server.

## Scope

**IN:**
- Daily cron (e.g. 06:00 UTC) that calls `opentelescope search --since <last run> --json`.
- For each new observation: download, render a web PNG (max 2048 px) and a thumbnail (400 px), then discard the ASDF.
- `gallery.json` with target, filter, date, coordinates and a link to the observation on MAST.
- Static site (plain HTML or MkDocs) published with `actions/deploy-pages`.
- GitHub Pages limits respected: published site ≤ 1 GB (compressed PNGs only, never FITS or ASDF; keep the last N months, e.g. ~600 images at ~1 MB); ~100 GB/month soft bandwidth (a migration trigger, measured by SPEC-20261209-0845-adoption-signals); deploys time out after 10 minutes (render in the job, publish only the result).
- Persisting the "last run" marker between runs.

**OUT:**
- Zoom/tiles and name search in the browser (SPEC-20261209-0845-static-viewer), except producing the data it needs.
- Hosting FITS or ASDF: the project points to MAST and does not redistribute data.

## Invariants

- NEVER publish FITS or ASDF files to Pages.
- ALWAYS keep the published site under 1 GB (the job fails before deploying if it would exceed it).
- NEVER depend on AWS for the gallery to work.

## Implementation

Workflow `gallery.yml` (schedule + manual dispatch): restore state (`gallery.json` + last-run marker), run `opentelescope search --since ... --json`, `opentelescope fetch`-like rendering per observation, prune entries older than N months, assemble with the docs site (one Pages deployment per repository), `actions/upload-pages-artifact` + `actions/deploy-pages`.

### Data model

| Entity | Fields / change |
|---|---|
| `gallery.json` entry | id, target, filter, date (UTC), ra, dec, png, thumbnail, mast_url (+ featured flag and tile path for the viewer) |

## Risks

- MAST timeouts make the daily job fail — mitigation: core retry/cache; the job is idempotent and the next run catches up from the last-run marker.
- Large L3 mosaics exceed runner disk/memory — mitigation: process one observation at a time and delete the ASDF right after rendering.

## Success signals

- The gallery updates by itself for 30 consecutive days without intervention.

## Open questions

- Does the gallery show every new observation or a curated selection?

## Acceptance criteria

- [ ] Scheduled workflow (daily) and manual dispatch exist and call `opentelescope search --since <last run> --json` | verify: `grep -q "schedule:" .github/workflows/gallery.yml && grep -q "opentelescope search" .github/workflows/gallery.yml`
- [ ] The build step renders a ≤2048 px PNG and a 400 px thumbnail per new observation, discards the ASDF and writes `gallery.json` with target, filter, date, coordinates and MAST link (fixtures, offline) | verify: `uv run pytest tests/test_gallery.py`
- [ ] The build fails before deploy if the site would exceed 1 GB, and prunes entries older than N months | verify: `uv run pytest tests/test_gallery.py -k "size or prune"`
- [ ] The gallery is live on GitHub Pages, deployed with `actions/deploy-pages` together with the docs site | evidence: manual @aliothbl
- [ ] The gallery updated by itself for 30 consecutive days without intervention | evidence: manual @aliothbl
