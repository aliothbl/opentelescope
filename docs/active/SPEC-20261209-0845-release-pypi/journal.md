# Journal — SPEC-20261209-0845

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-10 17:37
**Where I am:** activated on branch feat/release-pypi (commit b5d2e2b); no code yet
**Next step:** implement criteria 3 → 4 → 5 → 2 → 1 (release workflow last; it needs the user's PyPI/TestPyPI Trusted Publisher and the GitHub `pypi` environment)
**Last decision:** package stays `roman-explorer`, command `roman` (LOG 17:34)
**Current blocker:** none
**On resume, read:** this SPEC's main.md + LOG 17:34 + docs/features/archive.md (providers, CAOM fallback)

### Phases
| # | Description | Status | Updated |
|---|---|---|---|
| 1 | Public API `__all__` + docs + SemVer + changelog | pending | 2026-12-10 17:36 |
| 2 | `since` filter (+ cache key) | pending | 2026-12-10 17:36 |
| 3 | Product size in results | pending | 2026-12-10 17:36 |
| 4 | Install test matrix (Linux/macOS/Windows) | pending | 2026-12-10 17:36 |
| 5 | Release workflow (TestPyPI → PyPI, Trusted Publishing) | pending | 2026-12-10 17:36 |

### Confirmed facts / Likely inferences / Open questions
<!-- anti-hallucination by structure: separate what is KNOWN (verified in code/tests) from what is a GUESS (inferred) from what is OPEN. Never treat an inference as a fact. -->
- fact: this SPEC predates the multi-mission providers (SPEC-20261210-1711): its scope names only `archive.search` (Roman).
- fact: MAST search results carry no file size; sizes come from each dataset's product list (one extra request per row).
- fact (user 17:35): `since` and size for every mission; size only on request (`with_size` / `--with-size`).

### Key user answers

### Failed attempts

### Files touched

### Where I stopped

### Sessions (max 5 lines + 1 aggregate)

## LOG (append-only — NEVER edit old entries)
<!-- types: activation discovery decision attempt blocker unblock refactor note completion | new entry: specctl log -->

## 2026-12-10 17:35 — [activation] SPEC activated (branch feat/release-pypi, base main)

## 2026-12-10 17:35 — [decision] Package name stays roman-explorer, command roman

User decision 2026-12-10 17:34: "mantém roman-explorer e abre a release-pypi" — the PyPI package stays `roman-explorer` and the command stays `roman` despite the OpenTelescope project name (asked before release because a published PyPI name is hard to undo). The site explains the name in one line (SPEC-20261210-1725-site-landing).
⎿ commit 42398cb+dirty · 2 files changed, 2 insertions(+), 70 deletions(-)

## 2026-12-10 17:35 — [note] Scope questions raised after activation

Two questions put to the user at 17:35, nothing implemented until answered: (1) `since` and product size for jwst/hst too via providers.search (recommended yes); (2) product size fetched for every row or only on request (recommended on request: one product-list call per row). SNAPSHOT updated with phases and open questions.
⎿ commit b5d2e2b+dirty · 1 file changed, 15 insertions(+), 10 deletions(-)

## 2026-12-10 17:36 — [decision] since and size for every mission; size only on request

User 2026-12-10 17:35: "sim pros dois, segue as recomendações". (1) `since` also through providers.search and `roman search --since` for Roman, JWST and Hubble (CAOM fallback included), in every cache key. (2) Product size only on request: `with_size=True` / `--with-size` adds the level's science file size per row (one product-list call per row); default search unchanged. main.md IN and criteria 4–5 updated (contract change approved by the user).
⎿ commit 13493f1+dirty · 1 file changed, 4 insertions(+), 4 deletions(-)

## 2026-12-10 17:36 — [note] session-close: no code changed under this SPEC

The code changed in this session belongs to SPEC-20261210-1711 (mission providers) and SPEC-20261210-1713 (output polish), both archived with their journals. Under this SPEC only docs changed (activation, decisions 17:34/17:35, SNAPSHOT, main.md scope); no src/ or tests/ change yet. Next session starts the implementation from the SNAPSHOT.
⎿ commit 516aec0
