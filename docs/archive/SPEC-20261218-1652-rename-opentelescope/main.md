# SPEC-20261218-1652: Rename the package and the command to opentelescope

**Status:** done
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-18 16:52
**Activated:** 2026-12-18 16:52
**Completed:** 2026-12-18 17:37
**Paused at:** —
**Final commit:** `82505c8`
**Keywords:** rename, opentelescope, package, command, pypi, cache, public-api
**Features:** archive, cli, io, viz, docs
**Branch:** feat/rename-opentelescope
**Program:** —
**Workspace:** —
**Origin:** user at 2026-12-18 16:51 — "sim, vamos começar pelo nome"; package and command `opentelescope` chosen in the question that followed; "Ninguém o está utilizando ainda" (16:52)
**Summary:** The Python package, the import and the command become `opentelescope`, the name the project, repository and site already use, before 0.1.0 is published.

## Goal

The project is called OpenTelescope and already serves JWST and Hubble, but the package is `roman-explorer` and the command `roman`. Renaming a package on PyPI means creating another one, so the name is settled before the first final release. Nobody uses the package yet: the rename is clean, without compatibility code.

## Scope

**IN:**
- Distribution `opentelescope`, import `opentelescope`, command `opentelescope`.
- `RomanExplorerError`/`RomanExplorerWarning` → `OpenTelescopeError`/`OpenTelescopeWarning`; `RomanImage` → `TelescopeImage`.
- `ROMAN_EXPLORER_*` variables → `OPENTELESCOPE_*`; cache folder `opentelescope`; table metadata key `opentelescope`; FITS `ORIGIN = opentelescope` and `OT_VER` (was `RE_VER`).
- Tests, CI and release workflows, README, API.md, CHANGELOG, living docs and the `future/` drafts that cite the old names; `roman-get-cli` loses only its command rename.
- Publish 0.1.0rc3 as `opentelescope` (reserves the name and proves the pipeline).

**OUT:**
- `roman` alias, cache migration and reading tables saved by 0.1.0rc2.
- The `roman-explorer` project on PyPI: stays as it is (user's choice, 2026-12-18).
- The mission name `roman`, the `archive` module and mentions of the Roman telescope.
- The final 0.1.0 release, making the repository public, the website.

## Invariants

- NEVER rewrite history: `docs/archive/`, old LOG entries and SPEC ids keep the old names.
- NEVER change behavior other than names.
- NEVER push a release tag without the user's explicit OK.

## Implementation

Move `src/roman_explorer` to `src/opentelescope` with `git mv`, replace the identifiers, then review by hand each use of the bare word `roman` (command vs mission). Regenerate `uv.lock`.

### Data model

| Entity | Fields / change |
|---|---|
| Search table metadata | key `roman_explorer` → `opentelescope` |
| FITS primary header | `ORIGIN` value; `RE_VER` → `OT_VER` |
| Cache | `~/.cache/roman-explorer` → `~/.cache/opentelescope` |

<!-- Alternatives rejected by the user (2026-12-18): keeping roman-explorer; commands otel, roman-get, roman; yanking rc2 or publishing a redirect package. Publishing a name on PyPI is [irreversible]. -->

## Risks

- Someone takes `opentelescope` on PyPI first — mitigation: publish rc3 soon; a pending publisher does not reserve the name.
- The word `roman` is both the command and a mission — mitigation: manual review of each use.

## Success signals

- One name everywhere: repository, site, `pip install`, `import` and command.

## Acceptance criteria

- [x] The offline suite passes under the new name (2026-12-18 16:58, commit `67fe34c`, verify: exit 0) | verify: `uv run pytest`
- [x] Type check passes (2026-12-18 16:58, commit `67fe34c`, verify: exit 0) | verify: `uv run mypy src`
- [x] Lint and format pass (2026-12-18 16:58, commit `67fe34c`, verify: exit 0) | verify: `uv run ruff check . && uv run ruff format --check .`
- [x] `opentelescope --version` prints `opentelescope <version>` (2026-12-18 16:58, commit `67fe34c`, verify: exit 0) | verify: `uv run opentelescope --version | grep -q '^opentelescope '`
- [x] No old identifier in code, tests, workflows or package metadata (2026-12-18 16:58, commit `67fe34c`, verify: exit 0) | verify: `! git grep -nE 'roman[-_]explorer|ROMAN_EXPLORER|RomanExplorer|RomanImage|RE_VER' -- src tests .github pyproject.toml uv.lock API.md`
- [x] The wheel installs with pipx and the command runs on Linux, macOS and Windows (CI job `install`) | evidence: manual @aliothbl (2026-12-18 17:36, commit `82505c8`, evidence: CI run 50355374376 (pipx install on ubuntu, macos, windows: pass) and release run 50360034850 (install from TestPyPI on the three systems: pass))
- [x] 0.1.0rc3 is on PyPI as `opentelescope` (2026-12-18 17:36, commit `82505c8`, verify: exit 0) | verify: `curl -sf https://pypi.org/pypi/opentelescope/0.1.0rc3/json -o /dev/null`
