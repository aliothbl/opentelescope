# SPEC-20261209-0845: roman-get — one-command CLI for beginners, with READMEs in three languages

**Status:** draft
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-09 08:45
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** roman-get, cli, pipx, json, sesame, simbad, readme, i18n, pt-BR, es, phase-2, stage-a
**Features:** cli, docs
**Branch:** —
**Program:** roman-community
**Workspace:** —
**Origin:** user on 2026-12-09 07:30 — phase-2 doc "Spec fase 2: Roman para a comunidade" (2026-12-09, @Alioth), "Etapa A" and "Política de idiomas"; user chose a single CLI: the core's `roman` command renamed to `roman-get` in the same package
**Summary:** Turn the CLI into `roman-get`, which takes a target name to a PNG and a FITS in one command, with JSON output for scripts and install/first-use READMEs in English, Portuguese and Spanish.

## Goal

Anyone, without knowing Python, ASDF, MAST or WCS, installs with `pipx` and gets a ready PNG and FITS from a target name. It is the first phase-2 delivery: lowest cost, widest reach. It reuses the phase-1 public API only.

## Scope

**IN:**
- Rename the core CLI `roman` to `roman-get` (entry point in `pyproject.toml`, typer as in the core).
- `roman-get search <target>`: lists observations, resolving the name via Sesame/SIMBAD, with filter, date and size; `--since <date>` (from SPEC-20261209-0845-release-pypi).
- `roman-get fetch <target> --filter F158 --out ./dir`: downloads and writes `preview.png` and `.fits`.
- `roman-get preview <file.asdf>`, `roman-get convert <file.asdf> --to fits`, `roman-get info <file.asdf>` (target, filter, date, WCS).
- Human-readable output by default and `--json` on every command, for scripts (the gallery uses it).
- Shows the total size before downloading and asks for confirmation above a limit (default 2 GB); `--yes` skips it.
- MAST failures become clear messages ("MAST unavailable, try again in a few minutes"), never tracebacks.
- One-step install: `pipx install roman-explorer`.
- Language policy: English for code, docs, CLI messages and `--help`. `README.md` (English, links to the other versions at the top), `README.pt-BR.md` and `README.es.md` covering only install, first CLI use and where to ask for help.
- A CI test that checks the three READMEs contain the same commands, so translations do not go stale.

**OUT:**
- Any logic beyond calling the phase-1 public API (no reimplementation of search, download, preview or conversion).
- Tutorials in Portuguese or Spanish (tutorials are English only).
- Changes to the core SPEC contract.

## Invariants

- NEVER reimplement core logic in the CLI: every command calls the public API; if the API changes, the CLI follows.
- NEVER print a stack trace for an expected error without `--debug`.
- ALWAYS keep the same command set in the three READMEs (CI-enforced).

## Implementation

Typer app renamed; `fetch` = `search` → size check/confirmation → `download` → `save_png` + `to_fits`. Name resolution via the core `search(target=...)` (astroquery resolves through Sesame). `--json` serializes the same data the table shows. The README check extracts fenced shell commands from the three files and compares them.

### Data model

| Entity | Fields / change |
|---|---|
| `--json` output | per command: list/object with the fields of the human table (target, filter, date, size, paths) |

<!-- Alternatives: separate `roman-get` package, or `roman` and `roman-get` side by side — rejected by the user (2026-12-09 07:30): a single CLI, no duplication. -->

## Risks

- Renaming `roman` breaks users of the core command — mitigation: decide at activation whether `roman` stays as an alias for one release (open question).
- Spanish translation quality — mitigation: a named reviewer (open question below).

## Success signals

- A student installs with `pipx` and makes a PNG of M31 with a single command, following only the README in their language.

## Open questions

- Does `roman` remain as a deprecated alias of `roman-get`?
- Who reviews the Spanish README translation?

## Acceptance criteria

- [ ] `roman-get` exposes `search`, `fetch`, `preview`, `convert --to fits` and `info`, each with `--help` and exit code ≠ 0 on error without a traceback | verify: `uv run pytest tests/test_cli.py`
- [ ] `search M31` resolves the name and lists filter, date and size; `--since` filters by date (simulated MAST) | verify: `uv run pytest tests/test_cli.py -k search`
- [ ] `fetch` writes `preview.png` and a `.fits`, asks for confirmation above 2 GB and `--yes` skips it | verify: `uv run pytest tests/test_cli.py -k fetch`
- [ ] Every command accepts `--json` and prints valid JSON | verify: `uv run pytest tests/test_cli.py -k json`
- [ ] MAST unavailable after retries prints "MAST unavailable, try again in a few minutes" and exits ≠ 0 | verify: `uv run pytest tests/test_cli.py -k mast_unavailable`
- [ ] `README.md`, `README.pt-BR.md` and `README.es.md` exist, cross-linked, and CI fails if their commands differ | verify: `uv run pytest tests/test_readmes.py`
- [ ] A person outside the project installs with `pipx` and gets a PNG of M31 with one command following only the README in their language | evidence: manual @aliothbl
