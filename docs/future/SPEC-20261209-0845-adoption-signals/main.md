# SPEC-20261209-0845: Adoption signals — measure the six signals that gate the move to AWS

**Status:** draft
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-09 08:45
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** adoption, metrics, pypistats, goatcounter, traffic, github-insights, dashboard, phase-2
**Features:** docs
**Branch:** —
**Program:** roman-community
**Workspace:** —
**Origin:** user on 2026-12-09 07:30 — phase-2 doc "Spec fase 2: Roman para a comunidade" (2026-12-09, @Alioth), "Sinais de adoção"
**Summary:** Collect and chart, month by month, the six adoption signals and the decision rule that says when moving to AWS may be discussed — and when to move back.

## Goal

The move to AWS is a cost decision that needs evidence. This SPEC makes the six signals measurable, keeps their history beyond GitHub's 14-day window and shows them in one place.

## Scope

**IN:**
- The six signals and thresholds:

  | # | Signal | Threshold | How to measure |
  |---|---|---|---|
  | 1 | PyPI downloads | 5,000/month | pypistats, without mirrors |
  | 2 | GitHub stars | 500 | repository page |
  | 3 | Unique visitors to gallery and viewer | 3,000/month | GoatCounter (free, cookieless) |
  | 4 | External contributors | 10 with an accepted PR | repository insights |
  | 5 | GitHub Pages bandwidth | 70 GB/month (70% of the soft limit) | estimated: page views × average page weight |
  | 6 | On-demand processing requests | 20 different people | issues labeled `on-demand` |

- Decision rule: AWS is discussed only when at least 3 of the 6 signals stay above threshold for 3 consecutive months, and one of them is signal 5 or 6. Rollback rule: if signals stay below threshold for 6 months after migrating, return to GitHub-only.
- A weekly workflow saves repository traffic (views and clones) to a CSV inside the repository, since GitHub keeps only 14 days.
- GoatCounter on the gallery and viewer pages.
- The `on-demand` issue label and an issue template for on-demand requests.
- A simple dashboard (notebook or Pages page) showing the six signals month by month and whether the rule is met.
- Qualitative signal recorded: use in at least 2 courses or institutions (issues or citations).

**OUT:**
- Any AWS resource (SPEC-20261209-0845-aws-on-demand).
- Cookies, accounts or personal data in analytics.

## Invariants

- NEVER collect personal data or use cookies for analytics.
- NEVER store tokens in the repository; the traffic workflow uses the Actions token or a repository secret.

## Implementation

`adoption.yml` weekly: GitHub traffic API → append to `docs/adoption/traffic.csv`; monthly snapshot of pypistats, stars, contributors, `on-demand` issues and GoatCounter API → `docs/adoption/signals.csv`; dashboard renders the CSVs and evaluates the rule.

### Data model

| Entity | Fields / change |
|---|---|
| `traffic.csv` | date, views, unique_views, clones, unique_clones |
| `signals.csv` | month, pypi_downloads, stars, unique_visitors, external_contributors, pages_gb_estimate, on_demand_requesters, rule_met |

## Risks

- The GitHub traffic API needs push access; the default token may not be enough — mitigation: a fine-grained token with read-only traffic scope as a repository secret.
- Pages bandwidth is an estimate — mitigation: document the formula and the average page weight used.

## Success signals

- Any month, anyone can open the dashboard and see whether the AWS rule is met, without asking the maintainer.

## Open questions

- Do the thresholds fit the goal, or should they be higher before spending on AWS?

## Acceptance criteria

- [ ] A weekly workflow appends repository views and clones to a CSV in the repository | verify: `grep -q "schedule:" .github/workflows/adoption.yml && test -f docs/adoption/traffic.csv`
- [ ] The six signals are collected monthly into `signals.csv` (offline test with recorded API responses) | verify: `uv run pytest tests/test_adoption.py`
- [ ] The rule "≥3 of 6 above threshold for 3 consecutive months, including signal 5 or 6" and the 6-month rollback rule are computed and tested | verify: `uv run pytest tests/test_adoption.py -k rule`
- [ ] GoatCounter is on the gallery and viewer pages, without cookies | evidence: manual @aliothbl
- [ ] The `on-demand` label and its issue template exist | verify: `test -f .github/ISSUE_TEMPLATE/on-demand.yml`
- [ ] The dashboard shows the six signals month by month and the rule status | evidence: manual @aliothbl
