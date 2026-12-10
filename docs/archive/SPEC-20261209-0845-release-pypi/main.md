# SPEC-20261209-0845: Release to PyPI with a stable public API and date-filtered search

**Status:** done
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-09 08:45
**Activated:** 2026-12-10 17:35
**Completed:** 2026-12-10 21:15
**Paused at:** —
**Final commit:** `a414990`
**Keywords:** pypi, release, trusted-publishing, semver, public-api, search-since, phase-2
**Features:** archive, cli
**Branch:** feat/release-pypi
**Program:** roman-community
**Workspace:** —
**Origin:** user on 2026-12-09 07:30 — phase-2 doc "Spec fase 2: Roman para a comunidade" (2026-12-09, @Alioth), section "Pré-requisitos da fase 1"; user chose a separate release SPEC so the core SPEC stays unchanged
**Summary:** Publish roman-explorer on PyPI, freeze the public API that phase 2 consumes, and add the date filter the gallery needs, so phase 2 can start.

## Goal

Phase 2 (CLI for beginners, tutorials, gallery, viewer) only consumes the phase-1 public API and never reimplements core logic. It may start only when the package installs with `pip`/`pipx`, the API for search, download, open, preview and FITS conversion is stable, tests run in GitHub Actions, and MAST search has retry and cache. The core SPEC (SPEC-20261208-1848-roman-explorer-nucleo) delivers the last two; this SPEC delivers the rest.

## Scope

**IN:**
- Depends on the core SPEC SPEC-20261208-1848-roman-explorer-nucleo being `done` (it lives on its own branch, so it is not a node of the program manifest).
- PyPI publishing from GitHub Actions on tag, with Trusted Publishing (OIDC, no stored token); TestPyPI dry run first. Package name `roman-explorer` (free on PyPI on 2026-12-09).
- A declared public API (`__all__` + docs page) for search, download, open, preview and FITS conversion, with a versioning policy (SemVer; breaking changes only in a major version and announced in a changelog).
- `archive.search(..., since=<date>)`: only observations newer than a date, needed by `roman-get search --since` and the gallery cron. Also `providers.search(..., since=...)` and `roman search --since` for every available mission (Roman, JWST, Hubble — CAOM fallback included), with `since` in every search cache key (user, 2026-12-10 17:35: "sim pros dois, segue as recomendações").
- Product sizes in bytes, **on request only** (one product-list request per row): `search(..., with_size=True)` / `roman search --with-size` adds the size of the level's science file to each row, for every available mission; default searches stay one MAST request (user, 2026-12-10 17:35). Needed by the size confirmation of `roman-get fetch`.
- `pipx install roman-explorer` works on a clean machine (Linux, macOS, Windows) with Python 3.11+.

**OUT:**
- The `roman-get` command itself and its new commands (SPEC-20261209-0845-roman-get-cli).
- Any change to the core SPEC's contract.

## Invariants

- NEVER store a PyPI token in the repository or in Actions secrets; publishing uses Trusted Publishing only.
- NEVER remove or change a public API name without a major version bump and a changelog entry.

## Implementation

Release workflow triggered by `v*` tags: build sdist + wheel with `uv build`, publish with `pypa/gh-action-pypi-publish` (OIDC). `since` maps to the MAST observation-date column found by the core's `remote` test (`archive._COLUMNS`). The public API is the set re-exported from `roman_explorer/__init__.py`.

### Data model

| Entity | Fields / change |
|---|---|
| search result Table | + observation date column (normalized name), + product size (bytes) |

<!-- Alternatives: publishing with an API token stored in secrets — rejected: Trusted Publishing removes the secret. -->

## Risks

- The MAST column for observation date is undocumented for `roman_wfi` — mitigation: discover it in the `remote` test and keep it in `archive._COLUMNS`.
- The first public version freezes names too early — mitigation: release as 0.x with the SemVer policy stating that 0.x minors may break, announced in the changelog.

## Success signals

- A stranger installs with `pipx install roman-explorer` and runs a search without cloning the repository.

## Acceptance criteria

- [x] Tag `v*` publishes sdist and wheel to PyPI through Trusted Publishing, after a successful TestPyPI run (2026-12-10 21:15, commit `a414990`, verify: exit 0) | verify: `test -f .github/workflows/release.yml && grep -q "id-token: write" .github/workflows/release.yml`
- [x] `pipx install roman-explorer` on a clean environment installs the command and `--help` exits 0 on Linux, macOS and Windows (CI matrix) (2026-12-10 21:15, commit `a414990`, verify: exit 0) | verify: `uv run pytest tests/test_install.py`
- [x] The public API (search, download, open, preview, to-fits) is listed in `__all__` and documented, with a SemVer policy and a changelog (2026-12-10 18:07, commit `0277185`, verify: exit 0) | verify: `uv run pytest tests/test_public_api.py`
- [x] `archive.search(since=...)` returns only observations after the date, on the simulated MAST and the 24 h cache keys include `since`; the same through `providers.search` for JWST and Hubble and `roman search --since` (2026-12-10 18:02, commit `b6931a5`, verify: exit 0) | verify: `uv run pytest tests/test_archive.py tests/test_providers.py tests/test_cli.py -k since`
- [x] With `with_size=True` / `--with-size`, the search result carries the science file size in bytes for Roman, JWST and Hubble; without it, no product-list request is made (2026-12-10 18:02, commit `b6931a5`, verify: exit 0) | verify: `uv run pytest tests/test_archive.py tests/test_providers.py tests/test_cli.py -k size`
