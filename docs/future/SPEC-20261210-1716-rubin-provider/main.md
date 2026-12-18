# SPEC-20261210-1716: Rubin (LSST) provider when public data allows

**Status:** draft
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-10 17:16
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** rubin, lsst, rsp, tap, data-preview, phase-1.5
**Features:** archive, cli
**Branch:** —
**Program:** multi-mission
**Workspace:** —
**Origin:** user on 2026-12-10 17:09 — "fizesse tipo fase 1.5 ou fase complementar da fase 1. A gente inclui de fato os outros lá, um James Webb [...] falar dos providers e implementar isso"; telescope list from the project chat 2026-12-10 17:08 (Roman, JWST, Hubble, TESS first; Gaia, Euclid, SDSS next; Rubin later)
**Summary:** Plan for a Rubin provider; only activated when Rubin data is publicly reachable without a data-rights account.

## Goal

Part of phase 1.5 of OpenTelescope (the project's new name, 2026-12-10; future site opentelescope.click; package and command `opentelescope` since SPEC-20261218-1652-rename-opentelescope).

Rubin/LSST will be the largest optical survey, but most of its data has a proprietary period for people with data rights. This SPEC keeps the slot in the provider registry and defines what to build when public access exists.

## Scope

**IN:**
- Before activation: check which Rubin data releases are public and how they are served (RSP TAP, images, cutouts).
- `RubinProvider` for public releases only: catalog cone search and image cutouts.

**OUT:**
- Anything that needs a Rubin data-rights account.

## Invariants

- NEVER ship code that requires data-rights credentials.

## Implementation

To be detailed at activation, depending on the public services available then.

### Data model

| Entity | Fields / change |
|---|---|
| — | — |

## Risks

- Public access may not exist for years — mitigation: the mission stays `planned` in the registry with a note.

## Success signals

- `opentelescope missions` explains clearly when Rubin will be available.

## Acceptance criteria

- [ ] Public access path for Rubin data confirmed and recorded in the journal at activation | evidence: manual @aliothbl
- [ ] Rubin cone search on a fake TAP service | verify: `uv run pytest tests/test_rubin.py`
