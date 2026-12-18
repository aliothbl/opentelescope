# Journal — SPEC-20261210-1725

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-18 19:16
**Where I am:** done; live and published from main, 9 of 9 criteria
**Next step:** issues #12 and #13; then SPEC-20261209-0845-aws-on-demand (search in the browser)
**Last decision:** close now; cost tag and Spanish review as issues
**Current blocker:** none
**On resume, read:** this SPEC's main.md

### Phases
| # | Description | Status | Updated |
|---|---|---|---|
| 1 | Site in three languages | done | 2026-12-18 18:37 |
| 2 | AWS, domain and automatic publication | done | 2026-12-18 19:09 |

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

## 2026-12-10 17:28 — [decision] Milestone A only; S3 + CloudFront; milestone B folded into aws-on-demand

Created from the owner's Portuguese draft SPEC (uploaded 2026-12-10 17:21, reviewed the same minute). User's answers: "pode criar a spec só com o marco A" (17:22); hosting "S3 + CloudFront Free (Recommended)"; milestone B "Fold into aws-on-demand (Recommended)"; size "M (Recommended)"; plan approved 17:24. main.md in English (CLAUDE.md); pt-BR/es/en texts copied verbatim as site content. Verify commands rewritten to check what each criterion claims (curl with Accept-Language, Lighthouse with the four categories on mobile, check:i18n in scope); root redirect fixed to a CloudFront Function. TAXONOMY docs widened to the project site; static-viewer untouched (gallery tiles may stay on GitHub Pages; decide at its activation). aws-on-demand received the milestone B design as "Proposed design" plus an open question on SQS/DynamoDB and budgets.
⎿ commit 0698310+dirty · 4 files changed, 45 insertions(+), 3 deletions(-)

## 2026-12-18 17:49 — [activation] SPEC activated (branch feat/site-landing, base main)

## 2026-12-18 18:29 — [note] site/ built locally in pt-br, es, en: i18n check 67 keys, no sideways scroll at 390 and 1440 px, switcher keeps #roadmap and stores lang, Lighthouse mobile (local) 95-100/100/100/100, ~97 KB. Pictures rendered with opentelescope: JWST M16 F1500W, Hubble M51 ibsa05koq F110W, Roman r0100601001001001001_0001_wfi01_f213

⎿ commit 1bc106b+dirty · 25 files changed, 4962 insertions(+), 5 deletions(-)

## 2026-12-18 18:29 — [note] differs from the contract, pending the user's OK: no React (plain script is enough for the copy buttons and the switcher); install from PyPI 0.1.0rc3 instead of git+https (the repository is private); example adds --instrument miri (without it the download also includes a 5.4 GB file); hero picture beside the title, not behind it

⎿ commit 1bc106b+dirty · 25 files changed, 4966 insertions(+), 5 deletions(-)

## 2026-12-18 18:36 — [decision] AWS account of the docekretcheu profile (user 18:32: docekretcheu); repository made public by the user (18:31), history scanned for keys, tokens, passwords, local paths: none. Infra as two CloudFormation stacks (site/infra/dns.yaml, site.yaml), validated, nothing created; the account's GitHub OIDC provider is reused

⎿ commit a7049d8+dirty · 5 files changed, 295 insertions(+)

## 2026-12-18 18:39 — [decision] user 18:37 Ta otimo: page approved with the four differences (no React, PyPI install, MIRI example, hero picture beside the title) and stage 1 (DNS zone) authorized; cost alerts go to the address the user gave in the chat, passed as a NoEcho parameter, never committed

⎿ commit 260d0e3

## 2026-12-18 19:01 — [note] live at https://opentelescope.click since 2026-12-18 18:57: stacks opentelescope-dns and opentelescope-site (us-east-1), first upload by hand, pay-as-you-go CloudFront. Checked live: language redirect (pt, es, other), www 301, HTTPS, 4 hreflang, OG images, 404; Lighthouse mobile 100 in the four categories for pt-br, es, en

⎿ commit bbc4453+dirty · 1 file changed, 21 insertions(+), 5 deletions(-)

## 2026-12-18 19:01 — [blocker] cost allocation tag project not listed by Billing yet (new tags can take up to 24 h): until it is activated the US$ 10 budget sees no cost

⎿ commit bbc4453+dirty · 2 files changed, 26 insertions(+), 6 deletions(-)

## 2026-12-18 19:10 — [discovery] GitHub Actions deploy failed (Not authorized to perform sts:AssumeRoleWithWebIdentity): this repository uses immutable OIDC subjects, repo:aliothbl@14023930/opentelescope@1488940165:ref:refs/heads/main, and the role expected repo:aliothbl/opentelescope:... Role fixed; run 50378048096 attempt 2 published the site from main at 19:09 (last-modified 20:09:59 GMT)

⎿ commit 2fe9dfd+dirty · 1 file changed, 6 insertions(+), 3 deletions(-)

## 2026-12-18 19:13 — [decision] contract amended, approved by the user (18:37 Ta otimo; 19:11 sim, fecha a SPEC agora e cria as duas issues). Before -> after: React islands -> plain scripts; picture behind the title -> beside it; install from git+https -> from PyPI; flat-rate Free plan -> pay-as-you-go; native Spanish review -> issue #13. Cost tag activation -> issue #12: the alerts exist but see no cost until then. Verify commands made runnable (check:live)

⎿ commit fd6b226+dirty · 3 files changed, 41 insertions(+), 12 deletions(-)

## 2026-12-18 19:14 — [note] verify: 6/7 criteria passed (commit `fd6b226`)

- PASS: `/` answers 302 to `/pt-br/`, `/es/` or `/en/` by `Accept-L…
- PASS: The three language files have the same keys and every secti…
- PASS: Banner and repository link on every page | verify: `npm --p…
- FAIL: `hreflang` (4 links), `sitemap.xml` and per-language OG ima…
- PASS: Valid HTTPS; `www` redirects to the apex | verify: `npm --p…
- PASS: Deploy by GitHub Actions with OIDC and no AWS key in secret…
- PASS: AWS Budgets with alerts configured | verify: `aws budgets d…

## 2026-12-18 19:16 — [note] verify: 1/1 criteria passed (commit `fd6b226`)

- PASS: `hreflang` (4 links), `sitemap.xml` and per-language OG ima…

## 2026-12-18 19:16 — [completion] landing live at https://opentelescope.click in pt-BR, es and en, published by GitHub Actions from main; 9/9 criteria. One check:live run failed with a network error and then passed 12 of 12 (60 of 60 page requests). Open: issue #12 (cost tag), issue #13 (Spanish review)

⎿ commit fd6b226+dirty · 4 files changed, 61 insertions(+), 14 deletions(-)
