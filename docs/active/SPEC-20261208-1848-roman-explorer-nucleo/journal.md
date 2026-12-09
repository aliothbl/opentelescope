# Journal — SPEC-20261208-1848

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-09 20:19
**Where I am:** tasks 1.0–9.0 DONE. QA round 1 REJECTED (BUG-02 High reduced PNG holes, BUG-01 Low) → fixed in 771fe5e → QA round 2 APPROVED (19/19 FR on real program 1006 data). Criteria 9/10; only the manual DS9 criterion remains (user, after QA per user 17:34). Real files for DS9 in tmp/qa/files/ (3 L2 _cal + 1 L3 _coadd). Mode AUTONOMOUS since 14:41
**Next step:** closing is the user's call (/spec close; `specctl close <id> --dry` first); push + PR. Criteria 10/10 (manual DS9 passed 20:15). Feature review cycle 1 APPROVED WITH OBSERVATIONS (19:57); its 3 Lows + README notes fixed (20:02)
**Last decision:** save_png reduces with a valid-only block mean, transparent only when a block has no valid pixel (BUG-02, journal 19:45)
**Current blocker:** none
**On resume, read:** main.md + techspec.md + tasks.md of this SPEC + LOG

### Phases
| # | Description | Status | Updated |
|---|---|---|---|
| 1 | PRD (/sdd-create-prd) | done | 2026-12-08 19:18 |
| 2 | Techspec (/sdd-create-techspec) | done | 2026-12-08 19:54 |
| 3 | Tasks (/sdd-create-tasks) | done | 2026-12-08 19:59 |
| 4 | Execution (/sdd-run-task, autonomous since 14:41) = tasks 1.0–9.0 | in progress (1.0–8.0 done) | 2026-12-09 16:38 |
| 5 | QA + feature review | pending | 2026-12-08 18:48 |

### Confirmed facts / Likely inferences / Open questions
- fact: uv 0.13.13 in ~/.local/bin (not on the shell PATH); cpython 3.11.18 and 3.12.16 managed by uv
- fact: lock = roman-datamodels 1.2.0, rad 1.2.1, asdf 6.0.0, asdf-astropy 0.12.0, gwcs 1.0.3, astroquery 0.4.12, astropy 8.0.3, numpy 2.4.6 (upgraded 17:25; real MAST files need rdm 1.2)
- fact: rdm 1.2: fixtures via Model.create_fake_data; L2 unit via optional meta.cal_step.flux; L2 err float16; L3 MosaicModel has no dq, metadata in instrument/observation/coadd_info; rdm.open(path) leak → open via asdf.open first; fixtures (roman_files: l2, l2_dn, l2_nowcs, l2_distorted, l2_bbox, l2_rect (48x80), l3, l1, flat, catalog, plain)
- fact: old LOG entries stay in PT (append-only); intake/ stays verbatim PT (formats §10); SPEC id/slug unchanged (R.1)
- fact: roman_wfi columns fileSetName/program/optical_element/productLevel (digits); only program 1006 has public data (2026-12-09); manual test uses 1006 (user 17:08)
- carry to 8.0: task 06 L-4 (--verbose must not set astroquery logger to DEBUG: it logs the token cookie); CLI may require ≥1 search filter (unfiltered search = whole mission, limit 5000)
- open (optional): task 03 N3 (RampModel romancal hint); task 02 review L5 (bool/non-str in DatasetId constructor), L6 (sign wording), L7 (visit_id 'got' wording); task 01 L4 (CI pins), L5 (CLI test → test_cli.py in 8.0)

### Key user answers
- 2026-12-08 19:22: bad dq = DO_NOT_USE only; cache ~/.cache/roman-explorer; install uv + Python 3.11
- 2026-12-08 20:18: "docs/ em inglês também"
- 2026-12-09 07:30: phase-2 doc → separate SPEC for release (PyPI + search by date); single CLI renamed roman-get; new TAXONOMY area `docs` only (everything phase-2 in docs); AWS as blocked draft; drafts on own branch from main
- 2026-12-09 06:18: FR-17/FR-18 "Reabrir + fortalecer"; "Sim, task 2.0"

### Failed attempts
- uv lock with asdf>=5.4,<6 (techspec) → unsatisfiable with rad 0.22

### Files touched
- pyproject.toml, uv.lock, .gitignore, LICENSE, README.md (stub), .github/workflows/ci.yml, docs/.spec-system.json, src/roman_explorer/* (incl. ids.py, io.py, convert.py, _meta.py, viz.py, archive.py), tests/* (incl. test_ids.py, test_io.py, test_convert.py, test_viz.py, test_archive.py, fakes.py, conftest fixtures)

### Where I stopped
- after task 6.0 commit (a2ecdbd) + verify (archive criterion reopened by user decision 12:37); docs/phase2-specs still based on 862b88d (rebase before its PR)

### Sessions (max 5 lines + 1 aggregate)
- 2026-12-08 19:22–20:23: techspec + tasks approved; task 1.0 implemented; switch to English
- 2026-12-09 06:15–07:12: FR-17/FR-18 reopened; task 2.0 (ids.py) done in 2 review cycles; task 3.0 (io.py) done in 2 cycles; phase-2 drafts + color draft; task 4.0 (convert.py) done in 3 cycles; task 5.0 (viz.py) done in 1 cycle + fixes; task 6.0 (archive.search) done in 2 cycles

## LOG (append-only — NUNCA editar entradas antigas)
<!-- tipos: ativação descoberta decisão tentativa blocker unblock refactor nota conclusão | entrada nova: specctl log -->

## 2026-12-08 18:48 — [ativação] SPEC criada e ativada (@aliothbl, branch feat/roman-explorer-nucleo, base main)

## 2026-12-08 18:48 — [decisão] Pipeline: completo; modo: gated

⎿ commit 1ff1e31+dirty · 1 file changed, 4 insertions(+), 5 deletions(-)

## 2026-12-08 18:48 — [nota] Fonte: spec do projeto 'Spec projeto Python para imagens do Roman' (2026-12-08, @Alioth); copiar o texto original para intake/ no /sdd-create-prd. 6 perguntas em aberto ficam para o PRD.

⎿ commit 1ff1e31+dirty · 1 file changed, 4 insertions(+), 5 deletions(-)

## 2026-12-08 19:18 — [decisão] PRD aprovado (RF-1..RF-19); critérios refinados com (cobre RF-n)

Respostas do usuário (2026-12-08 19:14): objetivo principal = catálogos de estrelas (catalog antes de color);
dado de teste = Galactic Plane Survey (programa 1004); nome roman-explorer, só uso próprio (sem PyPI);
roda local; repo público BSD-3-Clause.
Mudança de contrato aprovada pelo usuário: critério viz ampliado (preview + PNG); novos critérios
para suíte offline (RF-17) e README/LICENSE (RF-18); CI (RF-19) no critério de lint/tipos.
Spec original copiada para intake/spec-projeto-python-imagens-roman.md.
⎿ commit 1151d89+dirty · 1 file changed, 11 insertions(+), 8 deletions(-)

## 2026-12-08 19:54 — [decisão] Techspec aprovada (techspec.md)

Aprovada pelo usuário em 2026-12-08 19:22 ("Aprovar e seguir").
- MAST via astroquery MastMissions(mission="roman_wfi") em vez de Observations(obs_collection="ROMAN"): é a interface documentada para o Roman. Contrapartida: os nomes de colunas não estão documentados e ficam num mapa único validado pelo teste remote.
- Unidade: roman_datamodels 0.22 usa ndarray puro. L2 = MJy/sr se meta.cal_step.flux == COMPLETE, senão DN/s; L3 = MJy/sr.
- Pixels ruins = só DO_NOT_USE por padrão, com bad_bits configurável (escolha do usuário).
- Cache padrão em ~/.cache/roman-explorer (XDG, ROMAN_EXPLORER_CACHE) (escolha do usuário). Buscas em ECSV com hash dos parâmetros e TTL de 24 h; downloads atômicos .part + os.replace, com checagem de tamanho.
- FITS com SCI/ERR/DQ, gwcs.to_fits_sip(max_pix_error=0.1) e WCSERRMX = erro máximo numa grade 64x64 (arcsec).
- Versões: roman_datamodels 0.22.*, gwcs 0.24.*, asdf 5.x, astroquery >=0.4.12, travadas em uv.lock.
- Ambiente: o usuário autorizou instalar o uv no próprio usuário + Python 3.11 (o sistema só tem 3.10).
- Rejeitados: romancal (pesado), cache do astroquery (sem TTL), ASDF-in-FITS (o DS9 não lê).
⎿ commit 1151d89+dirty · 4 files changed, 29 insertions(+), 16 deletions(-)

## 2026-12-08 19:59 — [decisão] Tasks aprovadas: 9 tasks (tasks.md, 01..09_task.md)

Lista de alto nível aprovada pelo usuário em 2026-12-08 ("Aprovar as 9 tasks").
1.0 esqueleto+uv+CI (RF-17/19, LICENSE) · 2.0 ids (RF-6) · 3.0 io+fixtures (RF-7..10) · 4.0 convert (RF-11/12) · 5.0 viz (RF-13/14) · 6.0 archive.search (RF-1/3/4/5) · 7.0 archive.download (RF-2) · 8.0 cli (RF-15/16) · 9.0 README + remote + roteiro manual (RF-18, gate).
Dependências: 1→2→3→{4,5}; 1→2→6→7; {3..7}→8→9. Fase 4 (Execução) = tasks 1.0–9.0.
O teste remote (9.2) acessa a rede: pedir autorização ao usuário antes de rodar.
⎿ commit 1151d89+dirty · 4 files changed, 44 insertions(+), 17 deletions(-)

## 2026-12-08 20:17 — [decisão] task 01: asdf fixado em 3.x (rad 0.22 exige asdf<4)

O uv lock com asdf>=5.4,<6 (techspec) falhou: rad==0.22.0, dependência do roman_datamodels 0.22, exige asdf>=2.14.2,<4.0.
Aplicado o fallback previsto na techspec ("o lock indica o par compatível"): asdf>=3.3,<4. Resolvido: asdf 3.5.0.
Lock (83 pacotes): roman-datamodels 0.22.0, rad 0.22.0, asdf 3.5.0, asdf-astropy 0.12.0, gwcs 0.24.0, astroquery 0.4.12, astropy 8.0.3, numpy 2.4.6, matplotlib 3.11.2, typer 0.29.3, tenacity 9.2.1; dev: pytest 9.2.0, ruff 0.17.6, mypy 2.4.1.
Ambiente: uv 0.13.13 em ~/.local/bin (fora do PATH do shell: os comandos usam PATH="$HOME/.local/bin:$PATH" ou o usuário roda `uv python update-shell`); cpython 3.11.18 e 3.12.16 gerenciados pelo uv.
Smoke: mk_level2_image(64x64) → rdm.open → ImageModel, data NDArrayType (lazy: copiar com np.array na task 3.0), cal_step.flux=INCOMPLETE por padrão, meta.wcs avaliável.
⎿ commit 1151d89+dirty · 6 files changed, 85 insertions(+), 27 deletions(-)

## 2026-12-08 20:17 — [nota] task 01 review cycle 1: iniciado

⎿ commit 1151d89+dirty · 6 files changed, 94 insertions(+), 27 deletions(-)

## 2026-12-08 20:23 — [decisão] Project language switched to English (code, product, and docs/)

User decision (2026-12-08 20:18): "docs/ em inglês também" — after agreeing the public repo should be entirely in English.
Scope: src/, tests/, CLI and error messages, README, pyproject, CI, and docs/ (manifest lang pt → en, TAXONOMY, CONSTITUTION, claim, main/prd/techspec/tasks/NN_task, journal SNAPSHOT).
Unchanged by process rules: old journal LOG entries (append-only, stay in PT); intake/ verbatim source copy (rules/formats §10); SPEC id/slug (R.1); branch name.
Contract impact: PRD UX message examples become English; acceptance criteria are translated with the same meaning (no scope change).
Task 01 review cycle 1 is stale (ran on the PT version); a new cycle runs after the translation.
⎿ commit 1151d89+dirty · 6 files changed, 99 insertions(+), 28 deletions(-)

## 2026-12-08 20:23 — [nota] task 01 review cycle 1: APPROVED WITH OBSERVATIONS (stale: PT version; M1 .gitignore data/ also ignores tests/data/; L1-L7 low)

⎿ commit 1151d89+dirty · 6 files changed, 108 insertions(+), 28 deletions(-)

## 2026-12-08 20:28 — [note] task 01 review cycle 2: started (English version; M1 and L1-L4 addressed)

⎿ commit 1151d89+dirty · 14 files changed, 276 insertions(+), 184 deletions(-)

## 2026-12-08 20:47 — [decision] Per-task commits; lint label includes ruff format --check

User decisions (2026-12-08 20:47), answering "1 - sim / 2 - sim":
1. Commit after each task once its review approves, with the trailer `Spec: SPEC-20261208-1848-roman-explorer-nucleo` (R.17).
2. Manifest `commands.lint` = `uv run ruff check . && uv run ruff format --check .`, mirroring CI (closes task 01 review finding L5).
⎿ commit 1151d89+dirty · 14 files changed, 280 insertions(+), 184 deletions(-)

## 2026-12-08 20:55 — [note] task 01 review cycle 2: APPROVED WITH OBSERVATIONS (no Critical/High/Medium; L1 docstring + L2 test fixed after review; L3 lint label done by user decision; L4 CI double-trigger/tag pins and L5 move CLI test to test_cli.py in task 8.0 left open)

⎿ commit 1151d89+dirty · 14 files changed, 287 insertions(+), 184 deletions(-)

## 2026-12-08 21:08 — [note] verify: 3/9 criteria passed (commit `1dc11c7`)

- FAIL: `ids.parse_id` decomposes valid IDs and rejects invalid one…
- FAIL: `archive.search`/`download` apply filters, file and search …
- FAIL: `io.open_image` opens synthetic L2 and L3 with data/err/dq/…
- FAIL: `viz.preview` produces a figure with RA/Dec axes when there…
- FAIL: `convert.to_fits` writes SCI/ERR/DQ with WCS, unit, metadat…
- FAIL: CLI `search`, `download`, `info`, `preview`, `to-fits` work…
- PASS: Clean lint and types and the project CI workflow present (c…
- PASS: Default suite runs without network; tests against the real …
- PASS: README and BSD-3-Clause LICENSE present (covers FR-18) | ve…

## 2026-12-08 21:08 — [note] verify ticked 3 criteria; 2 are premature (README stub, no remote tests yet)

specctl verify (2026-12-08 21:08) marked [x]: lint/types/CI (FR-19, correct), offline suite (FR-17) and README/LICENSE (FR-18).
FR-17 and FR-18 passed only because their verify commands are weak: README.md is the task-1.0 stub and no @pytest.mark.remote test exists yet.
Treat both as NOT done in substance: re-verify at task 9.0; ask the user whether to reopen them now or strengthen their verify commands.
⎿ commit 1dc11c7+dirty · 4 files changed, 30 insertions(+), 18 deletions(-)

## 2026-12-09 06:23 — [decision] FR-17 and FR-18 criteria reopened; verify commands strengthened

User decision (2026-12-09 06:18), answering "Reabrir + fortalecer (Recomendado)" and "Sim, task 2.0":
- FR-17 unticked; verify now also requires `uv run pytest -m remote --collect-only -q` (exit 5 while no remote test exists).
- FR-18 unticked; verify now requires README `## Install` section and a `roman to-fits` usage example.
- Both checks confirmed failing today; expected to pass at task 9.0. Next: task 2.0 (ids.py).
⎿ commit 3c7a10d+dirty · 1 file changed, 2 insertions(+), 2 deletions(-)

## 2026-12-09 06:48 — [note] task 02 review cycle 1: started (ids.py + test_ids.py; 38 ids tests, full suite 58 passed, mypy/ruff clean)

⎿ commit 3c7a10d+dirty · 2 files changed, 11 insertions(+), 3 deletions(-)

## 2026-12-09 07:07 — [note] task 02 review cycle 1: APPROVED WITH OBSERVATIONS (M1 wrong component on bad separators; L1 unvalidated constructor; L2 no segment/observation rows; L3 log techspec deviations; L4 filename hint) — fixing M1, L1, L2, L4 before commit

⎿ commit 3c7a10d+dirty · 2 files changed, 15 insertions(+), 3 deletions(-)

## 2026-12-09 07:08 — [decision] ids.py deviations from techspec (task 02 review L3) and post-review fixes

- Fixed-width slicing + per-component checks instead of per-component regex: the 19-digit visit ID has no separators, so width slicing is the only way to attribute a bad digit.
- Techspec example "program: expected 5 digits, got 8" cannot happen: a wrong-length block is reported as component `visit_id` ("expected 19 digits (program 5 + ...)"), since we cannot tell which sub-field is short/long.
- Post cycle-1 fixes: M1 components checked left to right (bad separator -> visit_id, "__" -> exposure, "nope" -> prefix; empty ID -> prefix, no `format` component); L1 `DatasetId.__post_init__` validates ranges/detector/filter; L2 segment/observation rows; L4 filename suffix (`_cal`, `.asdf`) hints "pass the dataset ID, not a file name". 51 ids tests, suite 71 passed.
⎿ commit 3c7a10d+dirty · 2 files changed, 19 insertions(+), 3 deletions(-)

## 2026-12-09 07:11 — [note] task 02 review cycle 2: APPROVED (cycle-1 findings fixed; optional L5 bool/non-str in constructor, L6 sign wording, L7 visit_id 'got' wording left open)

⎿ commit 3c7a10d+dirty · 2 files changed, 26 insertions(+), 3 deletions(-)

## 2026-12-09 07:12 — [note] verify: 1/8 criteria passed (commit `2ce0b71`)

- PASS: `ids.parse_id` decomposes valid IDs and rejects invalid one…
- FAIL: `archive.search`/`download` apply filters, file and search …
- FAIL: `io.open_image` opens synthetic L2 and L3 with data/err/dq/…
- FAIL: `viz.preview` produces a figure with RA/Dec axes when there…
- FAIL: `convert.to_fits` writes SCI/ERR/DQ with WCS, unit, metadat…
- FAIL: CLI `search`, `download`, `info`, `preview`, `to-fits` work…
- FAIL: Default suite runs without network; tests against the real …
- FAIL: README and BSD-3-Clause LICENSE present (covers FR-18) (reo…

## 2026-12-09 07:25 — [decision] task 03 io.py: L3 dq derived, UnreadableFile, summary covers L1

Discovered against the installed rdm 0.22 (probe scripts in tmp/, not committed):
- MosaicModel (L3) has NO dq array (arrays: data, err, context, weight, var_*). Decision: RomanImage.dq for L3 is derived = DO_NOT_USE where weight <= 0 (no coverage) or data not finite, 0 elsewhere. Documented in the io.py module docstring. Techspec assumed dq existed for L3.
- rdm.open errors: missing → FileNotFoundError, text file → TypeError, non-Roman ASDF → KeyError('roman') AND it leaks the file handle. Decision: new errors.UnreadableFile(RomanExplorerError); _open() opens with asdf.open first inside an ExitStack and passes the AsdfFile to rdm.open, so nothing leaks.
- Schema placeholders (-999999 / 999999 / "?" / "N/A") are treated as "unknown" in summary (exposure time, wcsinfo center fallback).
- summary() also accepts L1 (level, detector, filter, exposure time, 3-D shape, unit DN, center from wcsinfo when set) so `roman info` works on any level; open_image(L1) still raises UnsupportedLevel.
- read_meta/RomanImage.meta = nested plain JSON-serializable dict (Time → ISO string, QTable → list of row dicts, gwcs left out), instead of to_flat_dict.
- astropy 8 + numpy 2.4: SkyCoord.to_string('hmsdms') emits a spurious RuntimeWarning; wrapped in np.errstate(invalid='ignore').
⎿ commit f0f7621+dirty · 2 files changed, 138 insertions(+), 1 deletion(-)

## 2026-12-09 07:27 — [note] task 03 review cycle 1: started (io.py + fixtures; suite 103 passed, mypy/ruff clean)

⎿ commit f0f7621+dirty · 3 files changed, 150 insertions(+), 2 deletions(-)

## 2026-12-09 07:42 — [note] task 03 review cycle 1: CHANGES REQUESTED (H1 leak test cannot fail: pytest turns gc ResourceWarning into PytestUnraisableExceptionWarning; H2 non-WFI Roman models misclassified as L1 / raw AttributeError; M1 UnreadableFile wording; L1-L6 low)

⎿ commit f0f7621+dirty · 3 files changed, 154 insertions(+), 2 deletions(-)

## 2026-12-09 08:07 — [note] task 03 review cycle 2: started (H1, H2, M1, L1-L6 fixed; H1 mutation-checked; suite 108 passed)

⎿ commit f0f7621+dirty · 5 files changed, 198 insertions(+), 3 deletions(-)

## 2026-12-09 08:42 — [note] task 03 review cycle 2: APPROVED (Low N1 article wording, N2 no-meta branch untested — fixed before commit; N3 RampModel romancal hint left open)

⎿ commit f0f7621+dirty · 5 files changed, 202 insertions(+), 3 deletions(-)

## 2026-12-09 08:43 — [note] verify: 1/7 criteria passed (commit `664058c`)

- FAIL: `archive.search`/`download` apply filters, file and search …
- PASS: `io.open_image` opens synthetic L2 and L3 with data/err/dq/…
- FAIL: `viz.preview` produces a figure with RA/Dec axes when there…
- FAIL: `convert.to_fits` writes SCI/ERR/DQ with WCS, unit, metadat…
- FAIL: CLI `search`, `download`, `info`, `preview`, `to-fits` work…
- FAIL: Default suite runs without network; tests against the real …
- FAIL: README and BSD-3-Clause LICENSE present (covers FR-18) (reo…

## 2026-12-09 08:45 — [decision] Phase-2 doc (user, 2026-12-09 07:30): SPECs go on a separate branch from main

User asked (07:22) to analyze "Spec fase 2 Roman para a comunidade" and create SPECs after task 3.0. Answers: separate release SPEC (PyPI + stable API + search by date) as phase-2 prerequisite, core SPEC unchanged; single CLI renamed roman-get in this package (stage A); new TAXONOMY area `docs` only, all phase-2 SPECs mapped to it; AWS stage E as blocked future draft; drafts + program manifest on own branch from main (dedicated docs PR).
⎿ commit 664058c+dirty · 4 files changed, 31 insertions(+), 19 deletions(-)

## 2026-12-09 09:02 — [decision] task 04 convert.py: FITS layout and deviations

Probed against gwcs 0.24 / astropy 8 (tmp/explore_sip*.py, not committed):
- to_fits_sip(bounding_box, max_pix_error=0.1, degree=None) fits order 3 on a ~1" polynomial distortion with ~1e-9" residual; fixture l2_distorted (conftest.distorted_wcs, DISTORTION=5e-3) exercises it, and a test proves the SIP terms matter (TAN-only error > 0.5").
- BUNIT: "DN" is not FITS-standard (astropy refuses) → "DN/s" written in generic form (JWST convention); MJy/sr written FITS-standard as "MJy sr-1".
- Deviation: the WCS goes to SCI, ERR AND DQ (techspec: SCI+ERR) so DS9 shows coordinates on every extension.
- DQ header DQSOURCE = 'pipeline' (L2) or 'derived' (L3), per the task-3.0 decision.
- Primary header adds TELESCOP, INSTRUME, LEVEL, FILENAME besides the techspec keys; keywords with placeholder values are omitted. PROGRAM from meta.observation.program (L2) / meta.basic.program (L3); DATE-OBS from exposure.start_time (L2) / basic.time_first_mjd (L3).
- Warnings are Python warnings (new errors.RomanExplorerWarning > NoWcsWarning, AstrometryWarning), not the NoWcs exception: conversion still succeeds. SIP fit failure → AstrometryWarning + FITS without astrometry instead of a traceback.
- New errors.OutputExists for overwrite=False; `out` may be a file or an existing directory.
- convert reuses io._number/_value (placeholder-aware meta readers).
⎿ commit 862b88d+dirty · 2 files changed, 55 insertions(+), 1 deletion(-)

## 2026-12-09 09:02 — [note] task 04 review cycle 1: started (convert.py + distorted fixture; suite 134 passed, mypy/ruff clean)

⎿ commit 862b88d+dirty · 3 files changed, 69 insertions(+), 2 deletions(-)

## 2026-12-09 10:11 — [note] task 04 review cycle 1: APPROVED WITH OBSERVATIONS — H1 NaN from gwcs bounding_box → WCSERRMX nan → raw ValueError; M1 'newdir/' written as file; M2 out==src overwrites the ASDF; M3 only square fixtures; L1-L5 low. Fixing all before commit, then cycle 2

⎿ commit 862b88d+dirty · 3 files changed, 73 insertions(+), 2 deletions(-)

## 2026-12-09 10:47 — [note] task 04 review cycle 2: started (H1 finite-only error + warning, mutation-checked; M1 trailing-slash dir; M2 out==input refused; M3 48x80 fixture; L1 atomic .part write; L2 narrowed except; L3 6 sig. digits; L4 techspec block; L5 _meta.py; suite 142 passed)

⎿ commit 862b88d+dirty · 5 files changed, 130 insertions(+), 42 deletions(-)

## 2026-12-09 10:51 — [note] task 04 review cycle 2: APPROVED WITH OBSERVATIONS — M1 x/y swap in WCS bbox/grid undetected by tests; L1 'file/' as out → raw FileExistsError; L2 SIP-side NaN dropped silently; L3 test class named after review. Fixing before commit, then cycle 3

⎿ commit 862b88d+dirty · 5 files changed, 134 insertions(+), 42 deletions(-)

## 2026-12-09 10:57 — [note] task 04 review cycle 3: started (M1 TestAxisOrder spies bbox + grid, CRPIX center, relative tolerance — mutation-checked: bbox swap 2 fail, grid swap 1 fail; L1 OutputExists for 'file/'; L2 FITS-side NaN → nan; L3 class renamed; suite 147 passed)

⎿ commit 862b88d+dirty · 5 files changed, 138 insertions(+), 42 deletions(-)

## 2026-12-09 11:06 — [note] task 04 review cycle 3: APPROVED (mutation checks re-run by reviewer; optional lows: test placement, hardcoded bbox in grid test, warning wording — fixed before commit)

⎿ commit 862b88d+dirty · 5 files changed, 142 insertions(+), 42 deletions(-)

## 2026-12-09 11:08 — [note] verify: 1/6 criteria passed (commit `0dde5de`)

- FAIL: `archive.search`/`download` apply filters, file and search …
- FAIL: `viz.preview` produces a figure with RA/Dec axes when there…
- PASS: `convert.to_fits` writes SCI/ERR/DQ with WCS, unit, metadat…
- FAIL: CLI `search`, `download`, `info`, `preview`, `to-fits` work…
- FAIL: Default suite runs without network; tests against the real …
- FAIL: README and BSD-3-Clause LICENSE present (covers FR-18) (reo…

## 2026-12-09 11:15 — [decision] task 05 viz.py: rendering decisions (dataviz skill + visual check)

- Figures are built with matplotlib.figure.Figure, never pyplot: no window, no global state (default backend here is tkagg), so tests need no plt.close.
- astropy block_reduce defaults to SUM and trims partial edge blocks → save_png uses func=np.mean (bad mask with np.any); partial edge blocks dropped (documented).
- astropy ImageNormalize(clip=True) DROPS the mask (masked → 1 = white): found by rendering, not by tests. Use clip=False (colormap clamps). Regression test mutation-checked.
- Deviation (preview only): invalid pixels drawn in bad_color (default cyan, outside gray/viridis/magma) with a legend "flagged or non-finite pixel"; transparent over white looked like the brightest pixels. save_png keeps alpha 0 as specified.
- Colorbar ticks evenly spaced in normalized space (norm.inverse(linspace(0,1,6)), %.3g): data-space ticks overlapped under asinh.
- preview gains bad_bits and bad_color kwargs; new errors.NoValidPixelsWarning (all bad); NoWcsWarning reused. Invalid stretch/cmap/percentiles/bad_color/size → ValueError with the accepted values.
⎿ commit 0adf338+dirty · 1 file changed, 4 insertions(+)

## 2026-12-09 11:15 — [note] task 05 review cycle 1: started (viz.py; suite 181 passed, mypy/ruff clean; renders checked in tmp/render)

⎿ commit 0adf338+dirty · 2 files changed, 15 insertions(+), 1 deletion(-)

## 2026-12-09 11:24 — [note] task 05 review cycle 1: APPROVED WITH OBSERVATIONS (M1 ax in SubFigure → bare AssertionError; M2 techspec lacks bad_bits/bad_color/NoValidPixelsWarning; L1 unused fixture; L2 extreme aspect → empty PNG + numpy error; L3 float64 copy; L4 inline import) — fixing before commit

⎿ commit 0adf338+dirty · 2 files changed, 19 insertions(+), 1 deletion(-)

## 2026-12-09 11:26 — [note] task 05: cycle-1 findings fixed after the approving verdict (M1 SubFigure support + ValueError; M2 techspec block; L1-L4) — small, test-covered; committed without a second cycle

⎿ commit 0adf338+dirty · 3 files changed, 28 insertions(+), 1 deletion(-)

## 2026-12-09 11:28 — [note] verify: 1/5 criteria passed (commit `f493cc3`)

- FAIL: `archive.search`/`download` apply filters, file and search …
- PASS: `viz.preview` produces a figure with RA/Dec axes when there…
- FAIL: CLI `search`, `download`, `info`, `preview`, `to-fits` work…
- FAIL: Default suite runs without network; tests against the real …
- FAIL: README and BSD-3-Clause LICENSE present (covers FR-18) (reo…

## 2026-12-09 11:43 — [decision] task 6.0 archive.search: implementation decisions

- requests>=2.31 added as a direct dependency (HTTPError status mapping; already transitive via astroquery).
- New errors: MastQueryError (HTTP 4xx other than 401/403 → bad query, not retried) and UnexpectedMastResponse (expected columns missing; lists the available ones).
- Timeout: astroquery conf.timeout only accepts int → mast_conf.set_temp("timeout", math.ceil(settings.timeout)) per query.
- Single MastMissions.query_criteria call (coordinates/object_names + radius + limit + column criteria); `limit` exposed as a search parameter (default 5000).
- _COLUMNS (fileSetName/program/opt_elem/product_level) are PROVISIONAL → validate in the remote test (task 9.0).
- Retry: tenacity, transient = connection/timeout/HTTP 5xx; RetryError → MastUnavailable; 401/403 → AuthRequired.
- Cache: key = sha256 of normalized params JSON (no token); ECSV written atomically via .part; any cache write/cleanup failure only logs a warning (search still succeeds).
⎿ commit 6e11740+dirty · 3 files changed, 11 insertions(+)

## 2026-12-09 11:56 — [note] task 06 review cycle 1: CHANGES REQUESTED

C-1: client built outside mast_conf.set_temp → timeout ineffective; astroquery.exceptions.TimeoutError not treated as transient.
H-1: astroquery LoginError / InvalidQueryError / ResolverError not mapped to package errors (fake only raised requests errors).
M-1: _client ignores settings; M-2: tests patch MastMissions instead of _client (log decision). Lows: naive cache timestamp, unfiltered search, error message detail.
⎿ commit 6e11740+dirty · 4 files changed, 23 insertions(+), 1 deletion(-)

## 2026-12-09 12:11 — [decision] task 6.0 cycle-1 fixes: astroquery timeout/errors

- C-1: _client(settings) builds MastMissions inside mast_conf.set_temp("timeout", ceil(timeout)) (astroquery reads conf.timeout only in the constructor); its session also gets _TimeoutAdapter (real socket timeout = settings.timeout) and astroquery.exceptions.TimeoutError is transient.
- FR-3 kept as written (no scope change): astroquery folds HTTP 500 into InvalidQueryError, so a session response hook (_raise_server_error) raises requests.HTTPError for every 5xx before astroquery sees it → 500 is retried like 502/503.
- H-1: LoginError (rejected/expired token, at client construction) → AuthRequired with token-renewal guidance; InvalidQueryError → MastQueryError (astroquery message passed through); ResolverError → MastQueryError ("could not resolve the target name").
- M-2: tests patch archive.MastMissions (FakeMast) instead of archive._client so that _client's own logic (token, timeout, session setup) runs in every test; TestRealClient checks _client against the real astroquery class (no request at construction).
- Lows fixed: naive cache timestamp → cache ignored; error descriptions include the exception message. Low "unfiltered search queries the whole mission (limit 5000)" left as is: limit caps it, and the CLI (task 8.0) can require a filter.
⎿ commit 6e11740+dirty · 4 files changed, 30 insertions(+), 1 deletion(-)

## 2026-12-09 12:31 — [note] task 06 review cycle 2: APPROVED WITH OBSERVATIONS

No Critical/High. M-3: column-list/resolver requests (astroquery requests.get) and token login have no timeout; M-4: malformed MAST responses escape as raw TypeError/JSONDecodeError/KeyError; M-5: no end-to-end test of the 5xx hook through the real session. Lows: L-4 astroquery DEBUG logs token cookie (task 8.0 --verbose must not enable it); L-5 docstring; L-6 info only.
⎿ commit 6e11740+dirty · 4 files changed, 39 insertions(+), 1 deletion(-)

## 2026-12-09 12:34 — [decision] task 6.0 cycle-2 observations fixed (M-3, M-4, M-5, L-5)

- M-3 (FR-3 kept in full, no scope change): the whole MAST exchange (client build incl. token login, column list, name resolution, query) runs under _socket_timeout(settings.timeout) = temporary socket.setdefaulttimeout, which covers astroquery's bare requests.get calls; restored afterwards. Known trade-off: process-wide while a search runs (documented in the docstring).
- M-4: around client.query_criteria only, json.JSONDecodeError / KeyError / TypeError (astroquery's broken JSONDecodeError re-raise) / RuntimeError → UnexpectedMastResponse ("could not be read").
- M-5: TestRealClientTransport drives the real MastMissions with HTTPAdapter.send stubbed: HTTP 500 retried → MastUnavailable with per-request timeout and socket default checked; HTTP 400 → MastQueryError. Mutation checks: removing the 5xx hook or the socket timeout makes tests fail.
- L-4 carried to task 8.0: --verbose must not set astroquery's logger to DEBUG (it logs request headers incl. the token cookie).
- L-5 fixed (docstrings). L-6 informational (4xx on column list → MastUnavailable via astroquery's ConnectionError wrap).
⎿ commit 6e11740+dirty · 4 files changed, 45 insertions(+), 1 deletion(-)

## 2026-12-09 12:36 — [note] verify: 1/4 criteria passed (commit `a2ecdbd`)

- PASS: `archive.search`/`download` apply filters, file and search …
- FAIL: CLI `search`, `download`, `info`, `preview`, `to-fits` work…
- FAIL: Default suite runs without network; tests against the real …
- FAIL: README and BSD-3-Clause LICENSE present (covers FR-18) (reo…

## 2026-12-09 12:37 — [decision] archive criterion reopened and verify strengthened

specctl verify ticked the archive criterion (FR-1..FR-5, search + download) after task 6.0 although download is task 7.0. User (2026-12-09 12:40): "Reopen + strengthen (Recommended)". Criterion unticked; verify now `uv run pytest tests/test_archive.py && grep -q "def test_.*download" tests/test_archive.py`.
⎿ commit a2ecdbd+dirty · 4 files changed, 18 insertions(+), 11 deletions(-)

## 2026-12-09 12:39 — [note] verify: 0/4 criteria passed (commit `a2ecdbd`)

- FAIL: `archive.search`/`download` apply filters, file and search …
- FAIL: CLI `search`, `download`, `info`, `preview`, `to-fits` work…
- FAIL: Default suite runs without network; tests against the real …
- FAIL: README and BSD-3-Clause LICENSE present (covers FR-18) (reo…

## 2026-12-09 12:39 — [note] correction: user answer time in the previous entry is 12:37, not 12:40

⎿ commit a2ecdbd+dirty · 4 files changed, 30 insertions(+), 11 deletions(-)

## 2026-12-09 14:41 — [note] task 7.0 in progress (uncommitted): archive.download + fake + tests written, not yet run

User approved task 7.0 (gate, 2026-12-09 12:4x). Written: archive.download (dataset ids via parse_id, product list + ASDF filter with retry, per-file download into a private .download-* dir next to the target, size check, os.replace; astroquery download_file ERROR status rebuilt into HTTPError/ConnectionError for retry; size mismatch → UnexpectedMastResponse, not retried), FakeMast download support, download tests in tests/test_archive.py. The test run was interrupted by the user; tests not yet run, no review yet.
Open: user asked (14:40) about running without per-task gates; awaiting answer on switching the execution mode gated → autonomous.
⎿ commit 93d70a8+dirty · 3 files changed, 494 insertions(+), 7 deletions(-)

## 2026-12-09 14:41 — [decision] Execution mode: gated → autonomous (tasks 7.0–9.0)

User (2026-12-09 14:41): "sim, muda pra autônomo e segue até a 9.0".
Autonomous: no per-task gate; each task still implemented → review loop (max 3) → commit → tick → verify → SNAPSHOT. Still stop and ask for: changes to acceptance criteria/scope (R.6.2), review findings persisting after 3 cycles, and the 9.0 inputs only the user has (real program-1004 ID, MAST token for the remote test, manual DS9 check).
⎿ commit 93d70a8+dirty · 4 files changed, 502 insertions(+), 9 deletions(-)

## 2026-12-09 16:07 — [decision] task 7.0 archive.download: implementation decisions

- Input: Table (column _COLUMNS["dataset"]), one ID or a list; every ID validated with ids.parse_id and canonicalized (str(DatasetId)) BEFORE contacting MAST; repeats dropped, input order kept.
- Products: client.get_product_list(id) + filter_products(extension="asdf"), with retry; empty → MastQueryError naming the dataset; unreadable list → UnexpectedMastResponse. _PRODUCT_COLUMNS (filename, size, uri) provisional → remote test (task 9.0).
- Per-file download (public astroquery API download_file(uri, local_path, cache=False)) into a private `.download-*` dir created NEXT TO the target (techspec said "inside the cache": changed so os.replace works when `dest` is on another filesystem); the dir is always removed.
- astroquery download_file swallows HTTPError into status "ERROR" + message: _download_error rebuilds a requests.HTTPError from the "NNN Client/Server Error" text so the same retry/mapping applies (5xx/429 retried, 401/403 → AuthRequired, other 4xx → MastQueryError); no status → ConnectionError (retried). AuthenticationWarning silenced (we raise AuthRequired).
- Size mismatch after a complete transfer → UnexpectedMastResponse, NOT retried (a truncated stream already surfaces as a connection error and is retried); a stale file at the target is only replaced by a complete one. MAST row without size → file downloaded again each time (cannot verify), with a WARNING.
- Whole download under _socket_timeout(settings.timeout); client built once with retry.
- Mutation checks: disabling the size check or the skip check makes tests fail.
⎿ commit 93d70a8+dirty · 4 files changed, 508 insertions(+), 9 deletions(-)

## 2026-12-09 16:11 — [decision] task 8.0 cli: implementation decisions

- Errors: RomanExplorerError and OSError → "error: <message>" on stderr, exit 1 (--debug prints the traceback first); plain ValueError from the library (argument values: radius, stretch...) → typer.BadParameter, exit 2 (usage); typer/click usage errors exit 2.
- Logging: only the "roman_explorer" logger gets a stderr handler with a "<level>: message" prefix (WARNING default, -v INFO, --debug DEBUG); astroquery's logger is never touched (task 06 L-4: at DEBUG it prints request headers incl. the token cookie). Our warnings (RomanExplorerWarning) shown as "warning: message"; third-party warnings only with --debug. Logger state and warnings.showwarning are restored on ctx close (no leak between CliRunner invocations/tests).
- search: requires at least one of --target/--ra-dec/--program/--filter (task 06 Low: an unfiltered search would scan the whole mission); prints dataset/program/filter/level columns (all columns if none present), count on stderr; -o writes the full table as ECSV.
- download: IDs or --from table.ecsv (exactly one); paths on stdout, one per line; per-file "info: downloading ..." on stderr even without -v (PRD feedback); astroquery's progress bar (stdout) only when stdout is a TTY so piped paths stay clean.
- info: io.summary for L1/L2/L3 (summary already supports L1; no separate read_meta path needed).
- preview: -o required; default bare PNG via save_png (--size), --axes → viz.preview + savefig(dpi=150).
- to-fits: -o taken as str so a trailing "/" (directory) reaches convert.to_fits intact.
- The task-1.0 CLI skeleton tests moved from test_config.py to test_cli.py (task 01 review L5).
⎿ commit 93d70a8+dirty · 6 files changed, 798 insertions(+), 28 deletions(-)

## 2026-12-09 16:15 — [note] task 07 review cycle 1: CHANGES REQUESTED

C-1: a stream cut mid-transfer raises requests ChunkedEncodingError (not ConnectionError) → not retried, escapes raw. Correction to the 16:07 decision: "a truncated stream already surfaces as a connection error and is retried" was WRONG for astroquery 0.4.12.
H-1: no products → real client returns a column-less table and filter_products raises KeyError('filename') → wrong message.
M: progress=False reads the whole file into memory in astroquery; duplicate filenames not deduplicated. L: stale .download-* dirs; techspec still says download_products/.part; type: ignore → functools.partial.
⎿ commit 93d70a8+dirty · 6 files changed, 810 insertions(+), 28 deletions(-)

## 2026-12-09 16:18 — [decision] task 7.0 cycle-1 fixes (C-1, H-1, M, L)

- C-1: requests ChunkedEncodingError / ContentDecodingError (stream cut mid-transfer) are transient → retried (corrects the 16:07 decision, see the 16:15 note). Test raises them.
- H-1: an empty product list (astroquery: a table without columns) → MastQueryError "no ASDF product for dataset X", checked before filter_products; the filename column is checked before filtering too.
- M: download_file always called with verbose=True (verbose=False buffers the whole file in memory); progress=False hides the bar by raising astroquery's log level to WARNING for the call (never lowered: task 06 L-4). Duplicate file names in a product list → downloaded once.
- L: `.download-*` dirs older than 24 h are removed before a download (recent ones may belong to a parallel run); techspec updated (deviation block for tasks 6.0–7.0, On-disk cache, Download, test injection); functools.partial replaces the type: ignore.
⎿ commit 93d70a8+dirty · 7 files changed, 935 insertions(+), 31 deletions(-)

## 2026-12-09 16:20 — [note] task 9.0 prepared (uncommitted): remote test, README, manual script, ARCHITECTURE

- tests/remote/test_mast_live.py (@remote): get_column_list → tests/data/roman_wfi_columns.json + check of archive._COLUMNS; search program 1004 L2 limit 5 (skips with an explicit reason if MAST has no public data); download 1 → open_image → to_fits (prints WCSERRMX). Collected: 3 tests.
- README: install (uv/pip from git), Python example, command table, cache + MAST_API_TOKEN, astrometry accuracy (measured WCSERRMX value pending the manual test), development/tests, license.
- evidence/manual-test-script.md: commands for the PRD main flow + DS9 vs Gaia check table.
- docs/ARCHITECTURE.md: region → feature map (archive, io, viz, cli) + flows.
- Pending the user: authorization to run `uv run pytest -m remote` (network, task 9.2); the manual DS9 test. Risk: science operations start 2027-01-01, so public 1004 L2 data may not exist yet (prd Known Risks).
⎿ commit 93d70a8+dirty · 9 files changed, 1061 insertions(+), 44 deletions(-)

## 2026-12-09 16:23 — [note] task 07 review cycle 2: APPROVED WITH OBSERVATIONS

All cycle-1 findings fixed (C-1 verified with a real MastMissions client against a local server cutting the stream). Lows: L-1 techspec still mentions .part at 3 places; L-2 test sets astroquery log level attribute directly; L-3 _astroquery_progress docstring should say it is process-wide. Fixed before commit.
⎿ commit 93d70a8+dirty · 9 files changed, 1070 insertions(+), 44 deletions(-)

## 2026-12-09 16:26 — [note] verify: 4/4 criteria passed (commit `2ce9a06`)

- PASS: `archive.search`/`download` apply filters, file and search …
- PASS: CLI `search`, `download`, `info`, `preview`, `to-fits` work…
- PASS: Default suite runs without network; tests against the real …
- PASS: README and BSD-3-Clause LICENSE present (covers FR-18) (reo…

## 2026-12-09 16:26 — [note] verify after task 7.0 ticked 3 criteria from uncommitted 8.0/9.0 work: reverted

`specctl verify` runs on the working tree, which held the uncommitted task 8.0/9.0 files, so it ticked the CLI, offline-suite and README criteria with the evidence commit 2ce9a06 (task 7.0), which does not contain that work. Those three ticks were reverted to [ ] (criteria text and verify commands unchanged); they are re-verified after the task 8.0 and 9.0 commits. The archive criterion tick (2ce9a06) is legitimate. Lesson: run verify with only the committed task's changes in the tree (or right after each task commit).
⎿ commit 2ce9a06+dirty · 8 files changed, 414 insertions(+), 42 deletions(-)

## 2026-12-09 16:26 — [note] state at 16:28: task 8.0 review cycle 1 running

Uncommitted in the tree: task 8.0 (cli.py, test_cli.py, test_config.py) under review cycle 1; task 9.0 (README.md, docs/ARCHITECTURE.md, tests/remote/, evidence/manual-test-script.md) prepared, review not started. SNAPSHOT updated at 16:27 (commit after task 7.0) and still current.
⎿ commit 3c1981c+dirty · 4 files changed, 397 insertions(+), 32 deletions(-)

## 2026-12-09 16:32 — [note] task 08 review cycle 1: APPROVED WITH OBSERVATIONS

H-1: astropy (and astroquery) wrap warnings.showwarning when imported lazily inside a command, so third-party warnings (AstropyDeprecationWarning from gwcs, x4 per L2 file) reach the user without --debug; CliRunner can't see it (astropy already loaded) → needs a subprocess test.
M-1: bad --from file (malformed ECSV / no dataset column) → usage error exit 2 instead of error exit 1; message points to Python search(). M-2: other exceptions still print a traceback without --debug (FR-16); catch-all must re-raise typer/click exceptions; set pretty_exceptions_show_locals=False.
Lows: --level as choices; restore via setLevel; search -o overwrites silently; formatter drops exc_info; test typing; weak assertion; no search -o → download --from test. All fixed before commit.
⎿ commit 3c1981c+dirty · 5 files changed, 402 insertions(+), 32 deletions(-)

## 2026-12-09 16:36 — [decision] task 8.0 cycle-1 fixes (H-1, M-1, M-2, Lows)

- H-1: third-party warnings are FILTERED (warnings.catch_warnings via ctx.with_resource; simplefilter("ignore") + "default" for RomanExplorerWarning unless --debug) instead of only hidden by our showwarning: astropy/astroquery wrap showwarning when imported lazily inside a command and print AstropyWarnings themselves. Subprocess tests run the installed `roman` script (CliRunner cannot reproduce it); mutation-checked.
- M-1: `download --from` reads the table itself: unreadable ECSV or no dataset column → "error: ..." exit 1 (message points to 'roman search -o').
- M-2: catch-all in _handle_errors → "error: unexpected error (Type: msg); run with --debug for details", exit 1; typer.Exit/Abort/TyperException (incl. usage errors) re-raised first (typer 0.29 bundles its own click: no `click` import). Typer(pretty_exceptions_show_locals=False).
- Lows: --level is a StrEnum choice (case-insensitive); logger restored with setLevel; `search -o` refuses an existing file unless --overwrite (checked before querying MAST); formatter appends exc_info tracebacks; tests typed (typer.testing.Result, Callable); assertion tightened; new search -o → download --from test.
⎿ commit 3c1981c+dirty · 5 files changed, 468 insertions(+), 33 deletions(-)

## 2026-12-09 16:38 — [note] verify: 1/3 criteria passed (commit `19443bb`)

- PASS: CLI `search`, `download`, `info`, `preview`, `to-fits` work…
- FAIL: Default suite runs without network; tests against the real …
- FAIL: README and BSD-3-Clause LICENSE present (covers FR-18) (reo…

## 2026-12-09 16:48 — [discovery] task 9.2 remote run (user-authorized 16:40): real roman_wfi columns and data

`uv run pytest -m remote` + 3 read-only probes (tmp/probe_*.py), 2026-12-09 16:41-16:47:
- Columns (138, saved to tests/data/roman_wfi_columns.json): dataset = fileSetName (OK), program = program (OK), filter = optical_element (NOT opt_elem; values uppercase, e.g. F213, F062), level = productLevel (NOT product_level; values are digits: L2 rows match productLevel="2", L3 rows show "3, 4" and match "3"; "L2" matches nothing).
- Public data: program 1004 has NO rows (science ops start 2027-01-01). All public L2 rows (5000+) and L3 skycells are program 1006 (F213, F062).
- L2 dataset IDs match ids.parse_id (r0100601001001001001_0001_wfi01_f213). L3 skycell IDs do NOT: r01006_p_v01001001001001_082m68x57y29_f213 (dataset_category "skycell").
- Product list columns: filename, size, uri, file_suffix, category, type... An L2 dataset lists 24 products: _cal.asdf (207 MB), _uncal.asdf (205 MB), _segm.asdf, _wcs.asdf, _cat.parquet, previews, plus ~15 CRDS reference files (roman_wfi_flat/linearity/refpix..., up to 738 MB). An L3 skycell lists _coadd.asdf (148 MB), _segm.asdf, _cat.parquet, _asn.json, previews.
- Consequence: download's extension="asdf" filter would fetch several GB of reference files per exposure → must select by file_suffix per level (_uncal L1, _cal L2, _coadd L3), as the techspec planned ("filtered by product suffix"); and L3 skycell IDs must be accepted.
⎿ commit 632a357+dirty · 2 files changed, 118 insertions(+), 13 deletions(-)

## 2026-12-09 17:08 — [decision] User: upgrade the Roman stack inside this SPEC; manual test uses program 1006

Remote run (16:51-16:58): the public _cal.asdf downloads, but rdm 0.22 cannot open it ("Unknown datamodel type: TaggedDict"): real files are written with roman_datamodels 1.2.0 / rad 1.2.1 / asdf 6.0.0 / gwcs 1.0.3 (all requires-python >=3.11, so FR-19's 3.11 CI is unaffected). Our pins: roman_datamodels>=0.22,<0.23, asdf<4, gwcs<0.25 (task 1.0; techspec "Known risks" anticipated a changing maker_utils API).
User answers (2026-12-09 17:00):
1. "Upgrade now, inside this SPEC (Recommended)" → repin roman_datamodels 1.2.x / rad 1.2.x / asdf / gwcs 1.0.x, adapt io/convert/viz/conftest, re-run full suite + remote test, techspec deviation.
2. "Use program 1006 (Recommended)" → the manual criterion in main.md, README and the manual script use program 1006 (program 1004 has no public data; 1006 has public L2 F213/F062 and L3 skycells).
Also fixed from the remote run (task 9.2): _COLUMNS filter=optical_element, level=productLevel with digit values; download selects ONE science file per dataset by file_suffix (_cal L2, _coadd L3, _uncal L1; level from the table's search metadata, else ID kind) instead of every ASDF (an L2 dataset lists ~15 CRDS reference files up to 738 MB); L3 skycell IDs accepted; CLI download --level.
⎿ commit 632a357+dirty · 8 files changed, 341 insertions(+), 71 deletions(-)

## 2026-12-09 17:13 — [note] task 09 review cycle 1: CHANGES REQUESTED (C-1 fixtures broken by rdm 1.2 upgrade in progress; H-1 README program 1004; H-2 manual script program 1004; M-1 manual commands need uv run + abs evidence paths; M-2 get_column_list no timeout; M-3 skip hides wrong filter values)

⎿ commit 632a357+dirty · 11 files changed, 484 insertions(+), 95 deletions(-)

## 2026-12-09 17:25 — [decision] task 09: Roman stack upgrade done (rdm 1.2) + remote run passes on real 1006 data

- Upgrade (user 17:08 "Upgrade now, inside this SPEC (Recommended)"): pins roman_datamodels>=1.2,<1.3, asdf>=4.1, asdf-astropy>=0.8, gwcs>=1.0,<1.1; lock rdm 1.2.0 / rad 1.2.1 / asdf 6.0.0 / asdf-astropy 0.12.0 / gwcs 1.0.3.
- io/convert: L3 filter from meta.instrument.optical_element, program from meta.observation.program, exposure time from meta.coadd_info.exposure_time, DATE-OBS from meta.coadd_info.time_first (meta.basic / resample.product_exposure_time gone in 1.2).
- conftest: maker_utils removed -> Model.create_fake_data; L2 cal_step built from the schema's required list (the fake L2CalStep node misses dark_decay / wfi18_transient); arrays keep schema dtypes (L2 err float16); AssociationsModel gone and every 1.2 model has meta -> read_meta "no metadata" tested with a stub.
- Offline: 338 passed; mypy, ruff clean.
- Remote (uv run pytest -m remote): 3 passed in 4:31. Program 1006 L2; downloaded r0100601001001001001_0001_wfi01_f213_cal.asdf, open_image + to_fits OK, WCSERRMX = 0.0056854 arcsec (written to README).
- Review cycle 1 findings fixed: C-1 (suite), H-1 (README 1006/F213, one science file per dataset, download --level), H-2 + M-1 + L-3 + L-4 (manual script: 1006, uv run, $EV/$TMP paths, quoted ds9 arg, FITS into tmp/), M-2 (socket timeout around get_column_list), M-3 (probe without level before skipping), L-1, L-2, L-5, L-6.
- techspec: deviation block for task 9.0 added.
⎿ commit 632a357+dirty · 17 files changed, 559 insertions(+), 151 deletions(-)

## 2026-12-09 17:29 — [note] task 09 review cycle 2: APPROVED WITH OBSERVATIONS (all 12 cycle-1 findings fixed; Lows L-1 asdf upper bound, L-2 DATE-OBS via str, L-3 skycell unknown-filter message, L-4 09_task/tasks still say 1004, L-5 remote client built outside socket timeout)

⎿ commit 632a357+dirty · 17 files changed, 576 insertions(+), 159 deletions(-)

## 2026-12-09 17:30 — [note] verify: 2/2 criteria passed (commit `39f5366`)

- PASS: Default suite runs without network; tests against the real …
- PASS: README and BSD-3-Clause LICENSE present (covers FR-18) (reo…

## 2026-12-09 17:33 — [decision] task 09 review cycle 2 Lows fixed before QA (user: "corrige os Lows antes do QA")

- L-1: pyproject asdf>=4.1,<7 and asdf-astropy>=0.8,<0.13 (lock unchanged: asdf 6.0.0, asdf-astropy 0.12.0; only the specifiers in uv.lock).
- L-2: no code change needed: convert reads image.meta built by io._plain, which writes every Time as .isot whatever its stored format; new test test_plain_writes_times_as_isot_whatever_their_format pins it.
- L-3: archive._canonical_id raises InvalidDatasetId(component "skycell filter") for an L3 skycell ID with an unknown filter instead of the exposure parser's visit_id message; test strengthened.
- L-4: fixed before the 39f5366 commit (09_task.md/tasks.md say 1006).
- L-5: remote tests build the MAST client inside archive._socket_timeout.
- Offline 339 passed; mypy, ruff clean. Remote tests not re-run (only test-side timeout scoping changed).
⎿ commit dbe6545+dirty · 6 files changed, 34 insertions(+), 11 deletions(-)

## 2026-12-09 19:22 — [note] QA round 1: REJECTED (18/19 FR passed; BUG-02 High FR-14 reduced PNG 7-23% transparent on real data; BUG-01 Low search -o missing folder)

- No UI: CLI run against the real MAST (program 1006, public), commit 860d4b3. Evidence: evidence/qa/qa-run.md + PNGs; report qa-report.md; bugs.md.
- Real data: 3 L2 _cal (~207 MB each) + 1 L3 skycell _coadd (466 MB) downloaded into tmp/qa/ (not committed). FITS: WCSERRMX 0.0057" (L2, TAN-SIP order 4), 0.0046" (L3, plain TAN); SCI/DQ identical to ASDF; headers complete.
- Discovery: public L2 _cal files are NOT flux-calibrated (cal_step.flux INCOMPLETE; photom COMPLETE, conversion_megajanskys in meta.photometry) -> info/FITS report DN/s correctly. L3 coadds are MJy/sr.
- Discovery: real L2 has ~0.8% DO_NOT_USE spread over the detector; save_png's "any bad pixel -> transparent block" rule makes 7% (1024 px) / 23% (512 px) of the PNG transparent -> BUG-02.
- Suite also passes on Python 3.12 (uv run --isolated --python 3.12): 339 passed. CI not yet run on GitHub (branch not pushed).
- Criterion FR-13/FR-14 left as is (its wording still holds); reopening is the user's call.
⎿ commit 860d4b3+dirty · 1 file changed, 3 insertions(+)

## 2026-12-09 19:45 — [discovery] BUG-02 root cause: save_png block reduction blanked any block with one bad pixel (gotcha for viz)

- viz.save_png reduced the bad mask with block_reduce(..., np.any) and averaged bad pixels in as 0. Real L2 files have ~0.8% DO_NOT_USE pixels scattered over the detector, so 7% (1024 px) / 23% (512 px) of the PNG went transparent. Synthetic fixtures have 3 isolated bad pixels, so tests never showed it.
- Fix (771fe5e): viz._reduce = sum of valid pixels / their count per block; transparent only when count == 0. Regression tests with 1% random bad pixels; mutation check done.
- Gotcha for viz feature: any reduction over a quality mask must be "valid-only mean"; test with real-like bad-pixel density, not only isolated pixels.
- BUG-01 root cause: cli.search wrote -o without mkdir of the parent (preview/to-fits did). Fixed in 771fe5e with regression test.
⎿ commit 771fe5e+dirty · 1 file changed, 6 insertions(+), 6 deletions(-)

## 2026-12-09 19:48 — [note] QA round 2: APPROVED (19/19 FR; BUG-01 and BUG-02 Verified on real program 1006 data; no new bugs)

- Report qa-report-02.md; evidence evidence/qa/BUG-02-fixed-512*.png, FR-14-l3-fixed-512*.png.
- BUG-02: same real L2 file, 512 px PNG 0.0027% transparent (was 22.8%), 1024 px 0.019% (was 7.2%), 2048 px 0.12%; L3 coadd 7.1% = exactly the area without coverage.
- BUG-01: search -o into a missing folder now creates it.
- Regression sweep at ce0878a: info/to-fits/preview --axes on WFI02 (WCSERRMX 0.0089"), cached search, download --from skips.
- Remaining: manual DS9 criterion (@aliothbl); then feature review (sdd-review-feature). Closing the SPEC is the user's call.
⎿ commit ce0878a+dirty · 2 files changed, 4 insertions(+), 4 deletions(-)

## 2026-12-09 19:57 — [note] feature review cycle 1: APPROVED WITH OBSERVATIONS (342 passed, mypy/ruff clean; 3 Lows: preview --axes -o missing folder, unused NoWcs error class, silent truncation at search limit)

⎿ commit d4f6164

## 2026-12-09 20:02 — [decision] feature review cycle 1 Lows fixed + README notes (user: "sim, corrige os Lows e o README")

- L-1: cli preview --axes creates the output folder before savefig (as save_png, to-fits, search -o). Test test_preview_axes_creates_missing_folders.
- L-2: errors.NoWcs removed (never raised; NoWcsWarning replaced it in tasks 4.0/5.0). techspec errors line updated.
- L-3: new TruncatedSearchWarning (RomanExplorerWarning): archive.search warns when the table has `limit` rows, for MAST and cached results; the CLI shows it as "warning: ...". Tests: test_result_at_the_limit_warns_even_from_cache, test_result_under_the_limit_does_not_warn, cli test_search_at_the_limit_warns.
- README: search cache ignores the token -> --refresh after setting/changing MAST_API_TOKEN; note on --limit and the truncation warning.
- Mutation checks: removing the mkdir / the warning makes the 3 new tests fail. Offline 346 passed; mypy, ruff clean.
- Not changed (reviewer recommendations, not findings): ValueError -> usage error mapping; CLI options for timeout/retries.
⎿ commit 4ef5ef6+dirty · 7 files changed, 56 insertions(+), 4 deletions(-)

## 2026-12-09 20:16 — [note] manual DS9 criterion PASSED (@aliothbl: "abriu, os valores batem com o Gaia"); criteria 10/10

- @aliothbl ran download (skip, file from QA) -> info -> preview (bare + --axes) -> to-fits on r0100601001001001001_0001_wfi01_f213 (program 1006) at 6bc31af; outputs identical to QA (WCSERRMX 0.005685").
- DS9 (saods9 via apt, installed for this run) opened tmp/field.fits[SCI]; RA/Dec at 3 Gaia DR3 stars (center + toward two opposite corners, positions propagated to 2026-11-09) match Gaia per the user. DS9 values not transcribed; ds9.png screenshot not saved.
- Independent check (evidence/gaia_stars.py): image centroid vs Gaia 0.010 / 0.013 / 0.017".
- specctl check 10 --evidence evidence/manual-test-script.md.
⎿ commit 6bc31af+dirty · 2 files changed, 33 insertions(+), 20 deletions(-)

## 2026-12-09 20:19 — [completion] roman-explorer core delivered: search/download/open/preview/convert Roman WFI data, API + roman CLI

- Package roman_explorer (Python 3.11/3.12, uv): ids (dataset ID parser), archive (MAST roman_wfi search with retry + 24 h cache; one science file per dataset, atomic file cache; token from MAST_API_TOKEN only), io (L2/L3 RomanImage, L1/any metadata, summary), convert (FITS SCI/ERR/DQ with SIP WCS + WCSERRMX), viz (preview with RA/Dec axes, reduced PNG with transparent bad pixels), cli (`roman search|download|info|preview|to-fits`).
- Stack: roman_datamodels 1.2 / asdf 6 / gwcs 1.0 / astroquery 0.4.12 (upgraded inside the SPEC: public files need rdm 1.2).
- Verification: 346 offline tests (3.11 and 3.12), 3 remote tests against MAST; QA round 2 APPROVED (19/19 FR on real program 1006 L2 + L3 data); feature review APPROVED WITH OBSERVATIONS (Lows fixed); manual DS9 check vs Gaia DR3 passed (@aliothbl). Criteria 10/10.
- Measured: WCSERRMX 0.0046-0.0089" on real files; image centroids vs Gaia 0.010-0.017".
- Feature docs: docs/features/{archive,io,viz,cli}.md (R.7).
- Out of scope / later: release on PyPI + search by date, color composites, catalogs (phase-2 drafts on branch docs/phase2-specs).
⎿ commit b7d875d
