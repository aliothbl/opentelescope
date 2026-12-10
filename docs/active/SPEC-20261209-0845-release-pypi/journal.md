# Journal — SPEC-20261209-0845

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-10 17:35
**Where I am:** activated on branch feat/release-pypi (commit b5d2e2b); no code yet
**Next step:** get the user's answers to the 2 open questions below, then implement criteria 3 → 4 → 5 → 2 → 1 (release workflow last; it needs the user's PyPI/TestPyPI Trusted Publisher and the GitHub `pypi` environment)
**Last decision:** package stays `roman-explorer`, command `roman` (LOG 17:34)
**Current blocker:** waiting for the user on the 2 open questions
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
- question: should `since` and the size also work for `--mission jwst|hst` via `providers.search`? (recommended: yes — same interface for every mission)
- question: size for every row, or only on request (`--with-size` / separate call)? (recommended: on request)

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
