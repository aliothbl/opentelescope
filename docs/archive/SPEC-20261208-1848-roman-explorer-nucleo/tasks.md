# Implementation Task Summary — roman-explorer core

**SPEC:** SPEC-20261208-1848-roman-explorer-nucleo · **PRD:** prd.md · **TechSpec:** techspec.md · **Created:** 2026-12-08 19:54 · **Mode:** gated

## Tasks

- [x] 1.0 Project skeleton, environment (uv + Python 3.11) and CI (FR-17, FR-19, LICENSE from FR-18) (2026-12-08 20:55, commit `1dc11c7`)
- [x] 2.0 `ids.py` — dataset ID parser (FR-6) (2026-12-09 07:11, commit `2ce0b71`)
- [x] 3.0 `io.py` + synthetic ASDF fixtures (FR-7, FR-8, FR-9, FR-10) (2026-12-09 08:14, commit `664058c`)
- [x] 4.0 `convert.py` — ASDF to FITS with SIP and WCSERRMX (FR-11, FR-12) (2026-12-09 11:12, commit `0dde5de`)
- [x] 5.0 `viz.py` — preview and PNG (FR-13, FR-14) (2026-12-09 11:27, commit `f493cc3`)
- [x] 6.0 `archive.search` — MastMissions, retry, 24 h cache, token (FR-1, FR-3, FR-4, FR-5) (2026-12-09 12:35, commit `a2ecdbd`)
- [x] 7.0 `archive.download` — file cache and atomic download (FR-2, FR-3) (2026-12-09 16:25, commit `2ce9a06`)
- [x] 8.0 `cli.py` — `roman` commands (FR-15, FR-16) (2026-12-09 16:37, commit `19443bb`)
- [x] 9.0 README, `remote` test and manual test script 1006 → DS9 (was 1004; user 2026-12-09 17:08) (FR-18, FR-17, manual criterion) (2026-12-09 17:31, commit `39f5366`)

## Dependencies

1.0 → 2.0 → 3.0 → {4.0, 5.0} · 1.0 → 2.0 → 6.0 → 7.0 · {3.0..7.0} → 8.0 → 9.0

## Mapping to the acceptance criteria (main.md)

| Criterion | Task |
|---|---|
| ids | 2.0 |
| archive | 6.0 + 7.0 |
| io | 3.0 |
| viz | 5.0 |
| convert | 4.0 |
| CLI | 8.0 |
| lint/types/CI | 1.0 (maintained in all) |
| offline suite | 1.0 (blocking) + 9.0 (`remote`) |
| README/LICENSE | 1.0 (LICENSE) + 9.0 (README) |
| real ID → DS9 (manual) | 9.0 |
