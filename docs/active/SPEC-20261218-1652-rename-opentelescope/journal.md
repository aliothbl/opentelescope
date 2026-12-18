# Journal — SPEC-20261218-1652

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-18 16:57
**Where I am:** rename applied, uncommitted; suite, mypy, ruff and the local pipx install pass
**Next step:** user OK to commit and open the PR; then specctl verify, CI install job, trusted publishers, tag v0.1.0rc3
**Last decision:** clean break to opentelescope, no alias or migration
**Current blocker:** none
**On resume, read:** this SPEC's main.md

### Phases
| # | Description | Status | Updated |
|---|---|---|---|
| 1 | Rename code, tests, workflows, docs | done | 2026-12-18 16:52 |
| 2 | Commit, PR, CI on three systems | pending | 2026-12-18 16:52 |
| 3 | Publish 0.1.0rc3 as opentelescope | pending | 2026-12-18 16:52 |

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
