# Journal — SPEC-20261218-1652

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-18 17:36
**Where I am:** done; 0.1.0rc3 on PyPI as opentelescope, 7 of 7 criteria
**Next step:** merge PR #8; then SPEC-20261210-1725-site-landing
**Last decision:** clean break to opentelescope, no alias or migration
**Current blocker:** none
**On resume, read:** this SPEC's main.md

### Phases
| # | Description | Status | Updated |
|---|---|---|---|
| 1 | Rename code, tests, workflows, docs | done | 2026-12-18 16:52 |
| 2 | Commit, PR, CI on three systems | done | 2026-12-18 17:36 |
| 3 | Publish 0.1.0rc3 as opentelescope | done | 2026-12-18 17:36 |

### Confirmed facts / Likely inferences / Open questions
<!-- anti-hallucination by structure: separate what is KNOWN (verified in code/tests) from what is a GUESS (inferred) from what is OPEN. Never treat an inference as a fact. -->
- fact:
- inference:
- question:

### Key user answers

### Failed attempts

### Files touched

### Where I stopped

### Sessions (max 5 lines + 1 aggregate)

## LOG (append-only — NEVER edit old entries)
<!-- types: activation discovery decision attempt blocker unblock refactor note completion | new entry: specctl log -->

## 2026-12-18 16:52 — [activation] SPEC created and activated (@aliothbl, branch feat/rename-opentelescope, base main)

## 2026-12-18 16:56 — [decision] package, import and command are opentelescope; clean break, no alias or migration; roman-explorer stays as is on PyPI (user, 2026-12-18: Ninguém o está utilizando ainda)

⎿ commit fb9418f+dirty · 59 files changed, 561 insertions(+), 439 deletions(-)

## 2026-12-18 16:57 — [note] user 16:53, next goal: Depois quero publicar para que rode e o pessoal possa utiliza-lo via web. Out of this SPEC; conflicts with the adoption gate of SPEC-20261209-0845-aws-on-demand, to be decided by the user

⎿ commit fb9418f+dirty · 59 files changed, 565 insertions(+), 439 deletions(-)

## 2026-12-18 16:58 — [note] verify: 5/6 criteria passed (commit `67fe34c`)

- PASS: The offline suite passes under the new name | verify: `uv r…
- PASS: Type check passes | verify: `uv run mypy src`
- PASS: Lint and format pass | verify: `uv run ruff check . && uv r…
- PASS: `opentelescope --version` prints `opentelescope <version>` …
- PASS: No old identifier in code, tests, workflows or package meta…
- FAIL: 0.1.0rc3 is on PyPI as `opentelescope` | verify: `curl -sf …

## 2026-12-18 17:22 — [decision] publish 0.1.0rc3 as opentelescope (user 17:21: cadastrei, pode publicar a rc3)

⎿ commit 2720e80+dirty · 1 file changed, 1 insertion(+), 1 deletion(-)

## 2026-12-18 17:36 — [note] verify: 1/1 criteria passed (commit `82505c8`)

- PASS: 0.1.0rc3 is on PyPI as `opentelescope` | verify: `curl -sf …

## 2026-12-18 17:36 — [completion] package, import and command are opentelescope; 0.1.0rc3 published on PyPI (run 50360034850) and installed from there; 7/7 criteria; user 17:30: quando terminar, fecha a SPEC e faz o merge do #8

⎿ commit 82505c8+dirty · 7 files changed, 14 insertions(+), 5 deletions(-)
