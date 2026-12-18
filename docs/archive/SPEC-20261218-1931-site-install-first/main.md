# SPEC-20261218-1931: Landing example starts with the install

**Status:** done
**Size:** S
**Owner:** @aliothbl
**Created:** 2026-12-18 19:31
**Activated:** 2026-12-18 19:31
**Completed:** 2026-12-18 19:47
**Paused at:** —
**Final commit:** `7d0a4f0`
**Keywords:** site, landing, install, uv, example
**Features:** docs
**Branch:** fix/site-install-first
**Program:** —
**Workspace:** —
**Origin:** user pasted the landing's example and got `command not found` (2026-12-18 19:29); chose "Instalar vira o primeiro passo" (19:30)
**Summary:** The copyable example on the landing installs the tool first, so pasting it works on a machine that has only uv.

## Goal

A visitor copies the example and it works. Today it assumes the tool is installed, and the install commands come two sections later.

## Scope

**IN:**
- `uv tool install` as the first line of the example, in the three languages.
- A line on what to do without uv or after "command not found", and a warning that the download can take minutes.

**OUT:**
- Changes to the tool or to the install section.

## Invariants

- ALWAYS keep the example runnable as pasted, with nothing installed but uv.

## Implementation

`site/src/pages/[lang]/index.astro` and the three i18n files.

### Data model

| Entity | Fields / change |
|---|---|
| i18n | new keys `after.need`, `after.need.link` |

## Risks

- `~/.local/bin` not in PATH right after the install — mitigation: the page says to run `uv tool update-shell`.

## Success signals

- Pasting the example on a clean machine produces the picture.

## Acceptance criteria

- [x] The example starts with the install command in the three pages, with the same i18n keys (2026-12-18 19:42, commit `93b8509`, evidence: local build: uv tool install is the first line in pt-br, es and en; check:i18n 69 keys; no sideways scroll at 390 and 1440 px)
- [x] The whole example, pasted as is, ends with the PNG created in a clean install (2026-12-18 19:47, commit `7d0a4f0`, evidence: clean uv tool dirs: install, search, download (153 MB, about 14 min on this network) and preview ran from the example; pilares.png 867812 bytes)
