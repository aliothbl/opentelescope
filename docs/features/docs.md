# Feature: docs

**Keywords:** readme, changelog, api, landing, roadmap, opentelescope.click
**Main files:**
  - README.md
  - site/
  - API.md
  - CHANGELOG.md
**Summary:** Community-facing docs and the project site: README, API.md and CHANGELOG in English; the landing in pt-BR, es and en.

## Specs for this feature
### Completed
- SPEC-20261218-1652-rename-opentelescope | 2026-12-18 | `67fe34c` | README, API.md, CHANGELOG and the drafts use `opentelescope`
- SPEC-20261210-1725-site-landing | 2026-12-18 | `718e840` | Landing at opentelescope.click in pt-BR, es and en, on S3 + CloudFront
- SPEC-20261218-1931-site-install-first | 2026-12-18 | `7d0a4f0` | The landing's example installs the tool first
### Planned (future/)
- SPEC-20261209-0845-aws-on-demand | Search and preview in the browser | next step

## Current state
README.md (install, commands, roadmap, releasing), API.md (public API and versioning policy) and CHANGELOG.md ship in the sdist. The landing (`site/`, Astro; AWS stacks in `site/infra/`) is live at https://opentelescope.click; `.github/workflows/site.yml` publishes it from main.

## Active architectural decisions

## Alternatives considered and rejected

## Gotchas
- SPEC-20261210-1725-site-landing | GitHub may issue immutable OIDC subjects (2026-12-18 19:10) — `repo:OWNER@ID/REPO@ID:ref:...`; an AWS role that expects `repo:OWNER/REPO:...` refuses the deploy. Read the prefix with `gh api repos/OWNER/REPO/actions/oidc/customization/sub`.
- SPEC-20261210-1725-site-landing | the US$ 10 budget filters by the tag `project` (2026-12-18 19:01) — it sees no cost until the tag is activated in Billing (issue #12).
