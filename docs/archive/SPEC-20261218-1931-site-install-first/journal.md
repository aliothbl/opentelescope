# Journal — SPEC-20261218-1931

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-18 19:47
**Where I am:** delivered; the example on the landing installs the tool first
**Next step:** none; merging the PR publishes the page
**Last decision:** install line inside the example (user, 19:30)
**Current blocker:** none
**On resume, read:** this SPEC's main.md

### Phases
| # | Description | Status | Updated |
|---|---|---|---|
| 1 | Example and texts in three languages, checked on screen and run in a clean install | done | 2026-12-18 19:48 |

### Confirmed facts / Likely inferences / Open questions
- fact: the whole example ran from empty uv directories; the 153 MB download took about 14 minutes on this network
- fact: `uv tool install` puts the command in `~/.local/bin`, which may not be in PATH; `uv tool update-shell` fixes it

### Key user answers
- 2026-12-18 19:30: "Instalar vira o primeiro passo"

### Files touched
- site/src/pages/[lang]/index.astro, site/src/i18n/{pt-br,es,en}.json

## LOG (append-only — NEVER edit old entries)
<!-- types: activation discovery decision attempt blocker unblock refactor note completion | new entry: specctl log -->

## 2026-12-18 19:31 — [activation] SPEC created and activated (@aliothbl, branch fix/site-install-first, base main)

## 2026-12-18 19:47 — [completion] The landing's example starts with uv tool install in the three languages; the whole example ran in a clean install

⎿ commit 7d0a4f0+dirty · 3 files changed, 11 insertions(+), 16 deletions(-)
