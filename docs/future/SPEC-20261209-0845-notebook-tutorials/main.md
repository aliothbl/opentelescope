# SPEC-20261209-0845: Notebook tutorials and documentation site on GitHub Pages

**Status:** draft
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-09 08:45
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** notebooks, tutorials, colab, binder, nbmake, papermill, mkdocs, sphinx, github-pages, phase-2, stage-b
**Features:** docs
**Branch:** —
**Program:** roman-community
**Workspace:** —
**Origin:** user on 2026-12-09 07:30 — phase-2 doc "Spec fase 2: Roman para a comunidade" (2026-12-09, @Alioth), "Etapa B"
**Summary:** Five English notebooks that take a newcomer from zero to a first Roman image, runnable in Colab/Binder, executed in CI and published as a documentation site on GitHub Pages.

## Goal

Someone with only a browser learns to find, open, display and understand Roman images, using the phase-1 API. CI runs every notebook so they do not break when the API changes.

## Scope

**IN:**
- Notebooks, in English, in this order:
  1. Find and download your first Roman image.
  2. What is inside an ASDF file (data, quality mask, metadata).
  3. Making a nice PNG: scale, contrast and stretch.
  4. Coordinates and WCS: find an object in the image.
  5. Combining filters into a color image.
- Each notebook runs end to end in under 10 minutes and downloads under 1 GB.
- CI executes every notebook (`nbmake` or `papermill`).
- Documentation site (MkDocs or Sphinx) on GitHub Pages with "Open in Colab" and "Launch Binder" buttons, including the API reference.

**OUT:**
- Tutorials in Portuguese or Spanish.
- The gallery and the viewer pages (their own SPECs), which share the same Pages site.

## Invariants

- ALWAYS execute every notebook in CI; a notebook that does not run blocks the merge.
- NEVER commit notebook outputs that contain downloaded data files.

## Implementation

Notebooks under `docs/tutorials/`, executed by `pytest --nbmake` in a CI job (network allowed, `remote`-style, scheduled + on docs changes). MkDocs with `mkdocs-jupyter` (or Sphinx + nbsphinx) builds the site; Colab/Binder badges per notebook. One GitHub Pages deployment per repository: the site build must also host the gallery and viewer outputs.

### Data model

| Entity | Fields / change |
|---|---|
| — | — |

## Risks

- Notebook 5 (color image) needs the `color` module, which is out of the core SPEC and has no SPEC yet — mitigation: open question below; the notebook stays in scope.
- A repository has one GitHub Pages site; docs, gallery and viewer must deploy together — mitigation: a single Pages workflow that assembles all three (shared with SPEC-20261209-0845-auto-gallery).
- Notebooks depend on live MAST data and may time out — mitigation: the core retry/cache; CI job with retries and a schedule outside peak hours.

## Success signals

- The five notebooks run without error in CI and in Colab.

## Open questions

- Which SPEC delivers the `color` module needed by notebook 5?
- MkDocs or Sphinx?

## Acceptance criteria

- [ ] The five notebooks exist in the order above, in English | verify: `ls docs/tutorials/0[1-5]_*.ipynb | wc -l | grep -q 5`
- [ ] CI executes all notebooks and fails if one errors, each under 10 minutes | verify: `uv run pytest --nbmake --nbmake-timeout=600 docs/tutorials`
- [ ] Each notebook downloads under 1 GB (measured in the CI run) | evidence: manual @aliothbl
- [ ] The documentation site builds and is published on GitHub Pages with "Open in Colab" and "Launch Binder" buttons per notebook | verify: `uv run mkdocs build --strict`
- [ ] The five notebooks run in Colab without error | evidence: manual @aliothbl
