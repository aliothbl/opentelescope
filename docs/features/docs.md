# Feature: docs

**Keywords:** readme, changelog, api, landing, roadmap, opentelescope.click
**Main files:**
  - README.md
  - API.md
  - CHANGELOG.md
**Summary:** Community-facing docs and the project site: today README, API.md and CHANGELOG, in English; the site is planned.

## Specs for this feature
### Completed
- SPEC-20261218-1652-rename-opentelescope | 2026-12-18 | `67fe34c` | README, API.md, CHANGELOG and the drafts use `opentelescope`
### Planned (future/)
- SPEC-20261210-1725-site-landing | Landing at opentelescope.click in pt-BR, es and en | first step to the browser version

## Current state
README.md (install, commands, roadmap, releasing), API.md (public API and versioning policy) and CHANGELOG.md ship in the sdist. The landing (`site/`, Astro; AWS stacks in `site/infra/`) is live at https://opentelescope.click; `.github/workflows/site.yml` publishes it from main.

## Active architectural decisions

## Alternatives considered and rejected

## Gotchas
