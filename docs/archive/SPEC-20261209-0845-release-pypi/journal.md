# Journal — SPEC-20261209-0845

## SNAPSHOT (overwrite — MUST fit in the first 60 lines of the file)

**Last updated:** 2026-12-10 21:15
**Where I am:** COMPLETE. 0.1.0rc2 published on PyPI (release run 48653072538 green: build → TestPyPI → install on 3 OS → PyPI; checked with uvx). rc1 burned on TestPyPI (dependency-confusion fix b0705ff). `__version__` back to 0.1.0.dev0. Gotchas TestPyPI dependency confusion and pip index cache added to cli.md (user 21:15).
**Next step:** `specctl close` → push → PR to main (docs-gate passes once docs/active/ is empty).
**Last decision:** user 21:13 — next version 0.1.0.dev0; 21:14 — close the SPEC
**Current blocker:** none
**On resume, read:** digest.md (archived).

### Phases
| # | Description | Status | Updated |
|---|---|---|---|
| 1 | Public API `__all__` + docs + SemVer + changelog | done (0277185) | 2026-12-10 18:15 |
| 2 | `since` filter (+ cache key) | done (b6931a5) | 2026-12-10 18:02 |
| 3 | Product size in results | done (b6931a5) | 2026-12-10 18:02 |
| 4 | Install test matrix (Linux/macOS/Windows) | implemented, CI pending (0054686) | 2026-12-10 18:14 |
| 5 | Release workflow (TestPyPI → PyPI, Trusted Publishing) | implemented (efd3485), owner setup pending | 2026-12-10 18:22 |

### Confirmed facts / Likely inferences / Open questions
<!-- anti-hallucination by structure: separate what is KNOWN (verified in code/tests) from what is a GUESS (inferred) from what is OPEN. Never treat an inference as a fact. -->
- fact: this SPEC predates the multi-mission providers (SPEC-20261210-1711): its scope names only `archive.search` (Roman).
- fact: MAST search results carry no file size; sizes come from each dataset's product list (one extra request per row).
- fact (user 17:35): `since` and size for every mission; size only on request (`with_size` / `--with-size`).

### Key user answers

### Failed attempts

### Files touched

### Where I stopped

### Sessions (max 5 lines + 1 aggregate)

## LOG (append-only — NEVER edit old entries)
<!-- types: activation discovery decision attempt blocker unblock refactor note completion | new entry: specctl log -->

## 2026-12-10 17:35 — [activation] SPEC activated (branch feat/release-pypi, base main)

## 2026-12-10 17:35 — [decision] Package name stays roman-explorer, command roman

User decision 2026-12-10 17:34: "mantém roman-explorer e abre a release-pypi" — the PyPI package stays `roman-explorer` and the command stays `roman` despite the OpenTelescope project name (asked before release because a published PyPI name is hard to undo). The site explains the name in one line (SPEC-20261210-1725-site-landing).
⎿ commit 42398cb+dirty · 2 files changed, 2 insertions(+), 70 deletions(-)

## 2026-12-10 17:35 — [note] Scope questions raised after activation

Two questions put to the user at 17:35, nothing implemented until answered: (1) `since` and product size for jwst/hst too via providers.search (recommended yes); (2) product size fetched for every row or only on request (recommended on request: one product-list call per row). SNAPSHOT updated with phases and open questions.
⎿ commit b5d2e2b+dirty · 1 file changed, 15 insertions(+), 10 deletions(-)

## 2026-12-10 17:36 — [decision] since and size for every mission; size only on request

User 2026-12-10 17:35: "sim pros dois, segue as recomendações". (1) `since` also through providers.search and `roman search --since` for Roman, JWST and Hubble (CAOM fallback included), in every cache key. (2) Product size only on request: `with_size=True` / `--with-size` adds the level's science file size per row (one product-list call per row); default search unchanged. main.md IN and criteria 4–5 updated (contract change approved by the user).
⎿ commit 13493f1+dirty · 1 file changed, 4 insertions(+), 4 deletions(-)

## 2026-12-10 17:36 — [note] session-close: no code changed under this SPEC

The code changed in this session belongs to SPEC-20261210-1711 (mission providers) and SPEC-20261210-1713 (output polish), both archived with their journals. Under this SPEC only docs changed (activation, decisions 17:34/17:35, SNAPSHOT, main.md scope); no src/ or tests/ change yet. Next session starts the implementation from the SNAPSHOT.
⎿ commit 516aec0

## 2026-12-10 17:48 — [discovery] Roman date column for since: exposure_start_time (L2 and L3)

Live probe (tmp/probe_dates.py, roman_wfi program 1006, select_cols="*") at 17:45: `exposure_start_time` is filled for L2 (e.g. 2026-11-09T11:58:00.517) and L3 (same value); `visit_start_time` is L2 only, `time_mean` L3 only, `filedate` is the processing date (2026-12-05/06). Decision pending implementation: Roman `since` filters on `exposure_start_time`. Still to check: JWST date column (candidates date_obs, date_beg, expstart) and the range syntax MAST accepts in a condition (">2026-06-01" vs "start..end"); HST CAOM fallback uses t_min (MJD). A first probe with count_only and no position hung past 300 s: keep probes small (program filter, limit 3, socket timeout 40 s). No src/ or tests/ change yet.
⎿ commit 5f36750

## 2026-12-10 17:50 — [note] session-close: root leftovers, not code; tmp/ survives branch switches

session-close keeps firing with no code change under this SPEC: its check counts any non-docs path in `git status`, and the only ones are the untracked root leftovers `found.ecsv` and `m51.png` from the user's CLI tests (deletion asked to the user at 17:49, not yet answered). Not applicable to this SPEC's code; no src/ or tests/ change yet.

Gotcha found meanwhile: this SPEC's git-ignored `tmp/` stays on disk when switching to main, so `specctl index` there treats release-pypi as active (PROGRAMS.md drops it from "ready") and lint reports "main.md missing". While working on another branch (docs/aws-on-demand-site-details, commit d768791) the folder was parked in the scratchpad and restored afterwards. Candidate for docs/features/<area>.md at close (spec-system gotcha).
⎿ commit cd22b52

## 2026-12-10 18:02 — [note] verify: 2/5 criteria passed (commit `b6931a5`)

- FAIL: Tag `v*` publishes sdist and wheel to PyPI through Trusted …
- FAIL: `pipx install roman-explorer` on a clean environment instal…
- FAIL: The public API (search, download, open, preview, to-fits) i…
- PASS: `archive.search(since=...)` returns only observations after…
- PASS: With `with_size=True` / `--with-size`, the search result ca…

## 2026-12-10 18:02 — [decision] since inclusive in UTC, date column per mission, size_bytes on request

Criteria 4 and 5 done (commit b6931a5, verify PASS 18:02). Choices made while implementing, for the user's review:
- `since` is inclusive (on or after, `>=`) and in UTC: a date means 00:00:00 UTC; a naive datetime is UTC; an aware one is converted. Accepted forms: date, datetime, ISO string (`2026-11-01`, `...T12:00:00Z`, offsets). The contract text says "after the date"; inclusive is the usual meaning of "since" (git, journalctl) and lets the gallery cron pass the date of its last run without losing that day.
- Date column per mission, from MAST's default result columns (live 17:58): Roman `exposure_start_time` (filled for L2 and L3), JWST `date_obs` (`date_beg` has the same value but is not in the default columns), Hubble `sci_start_time`; CAOM fallback: `t_min` range `[MJD(since), 100000]`. MAST filters server-side; rows are checked again client-side (rows without a date dropped). If MAST ever omits the date column, the server filter is trusted (no error). A mission without a date column refuses `since` with ValueError.
- Every result gains `obs_date` (ISO UTC to the second) when MAST gives the date column — the data model's "observation date column (normalized name)".
- `with_size` adds `size_bytes` (int, masked when MAST lists no science file, with a warning); one product-list request per distinct dataset, reusing one client; MAST down or refusing still fails the search.
- `since`/`with_size` enter the cache key only when used: cache keys of plain searches are unchanged.
- CLI: `roman search --since DATE --with-size`; the printed table shows `obs_date`/`size_bytes` only when asked. `--since` alone does not count as a search criterion (a whole-archive date query hung > 300 s in the probe).
Live check 18:00 (real MAST, --refresh): Roman program 1006 L2 since 2026-11-09T12:00 → 3 rows from 12:01:47, ~207 MB each; JWST 2731 L3 since 2022-06-05 → only the MIRI mosaic (2022-06-11), 130.8 MB; Hubble M51 WFC3 F160W since 2015 → 3 rows 2021–2026, ~16.6 MB, no CatalogFallbackWarning (the HST mission index answered again). Suite 437 passed (was 398), ruff/mypy clean.
⎿ commit b6931a5+dirty · 2 files changed, 11 insertions(+), 3 deletions(-)

## 2026-12-10 18:05 — [decision] User confirms since includes the day

User 2026-12-10 18:04: "sim, inclui o dia, segue pro critério 3" — `since` is inclusive (on or after the date, UTC), as implemented in b6931a5; criterion 4's wording "after the date" is read as "on or after".
⎿ commit b2a892d

## 2026-12-10 18:07 — [note] verify: 1/3 criteria passed (commit `0277185`)

- FAIL: Tag `v*` publishes sdist and wheel to PyPI through Trusted …
- FAIL: `pipx install roman-explorer` on a clean environment instal…
- PASS: The public API (search, download, open, preview, to-fits) i…

## 2026-12-10 18:08 — [completion] Criterion 3: public API, API.md, SemVer policy, CHANGELOG

Criterion 3 done (commit 0277185, verify PASS). Public API = `roman_explorer.__all__` (search, download, missions, open_image, preview, save_png, to_fits, Settings, __version__ + modules archive, config, convert, errors, ids, io, providers, viz) and each public module's `__all__` (errors and config gained one; archive adds Since, OBS_DATE_COLUMN, SIZE_COLUMN). Top-level search/download are the multi-mission `providers` functions (mission first: `rx.search("roman", ...)`); `archive.search` stays the Roman-only API. Names are imported lazily (PEP 562 `__getattr__`), so `import roman_explorer` loads no roman_datamodels/astroquery/matplotlib/asdf (tested in a subprocess) and `roman --help` start-up is unchanged. `__all__` is a literal list (ruff cannot read a computed one), checked against `_EXPORTS` + `_MODULES` by the test.
API.md (root) documents every public name, search-result columns and the versioning policy: SemVer; 1.0+ breaks only in a major; 0.x may break in a minor, never in a patch, always under **Breaking** in CHANGELOG.md; deprecate first with DeprecationWarning when possible; CLI follows the same rules; not covered: `_` names, message wording, MAST's own columns, cache layout. CHANGELOG.md (Keep a Changelog) starts at `## [0.1.0] — unreleased`. tests/test_public_api.py (19 tests) freezes the names in tests/data/public_api.json: removing a name fails until CHANGELOG + snapshot are updated (enforces the SPEC invariant); adding one fails until API.md documents it. README links API.md/CHANGELOG and lists --since/--with-size. Suite 456 passed, ruff/mypy clean.
⎿ commit 0277185+dirty · 2 files changed, 13 insertions(+), 2 deletions(-)

## 2026-12-10 18:13 — [note] Criterion 2: install test and CI matrix implemented; mark after CI

Criterion 2 implemented (commit after 73961e1, "test: install test ..."), not yet marked: its evidence is the new `install` CI job (ubuntu/macos/windows, Python 3.11, pipx mode), which needs a push.
Design (user 18:08: "sim, segue assim pro critério 2"): tests/test_install.py builds the wheel (`uv build --wheel`), checks its contents (package, py.typed, `roman = roman_explorer.cli:app`, Name/Version/Requires-Python/License-Expression, no tests/docs/scripts), installs it into a throwaway tool dir and runs `roman --help`, `--version`, `missions` from outside the checkout with a private cache. Mode by ROMAN_EXPLORER_INSTALL_TEST: `uv-offline` (default suite; `uv tool install --offline`; skip when the uv cache lacks packages) or `pipx` (CI; pipx, else `uvx pipx`; network; never skips). ROMAN_EXPLORER_INSTALL_TARGET can point at `roman-explorer==X` after the PyPI release.
Findings: (1) no pipx on this machine → `uvx pipx` fallback; (2) pipx refuses a PIPX_HOME that others can write — with umask 002 its venvs/ is group-writable — so the test runs subprocesses with umask 022 (POSIX); (3) the first offline run skipped (uv cache lacked asdf-astropy index data); after the networked pipx run the offline mode installs in ~2 s; (4) `py.typed` was missing (package is mypy-strict) → added (PEP 561).
Local evidence 18:2x: `ROMAN_EXPLORER_INSTALL_TEST=pipx uv run pytest tests/test_install.py` → 4 passed in 97 s (real pipx install with downloads); default suite 460 passed, ruff/mypy clean.
Why not marked now: a skipped run exits 0, so `specctl verify` could mark the criterion without any install; it will be marked after the CI matrix is green.
⎿ commit 0054686

## 2026-12-10 18:18 — [note] Criterion 1: release workflow implemented; real publication needs owner setup

Criterion 1 implemented in commit efd3485, not marked. `.github/workflows/release.yml` on tag `v*`: (1) build job: tag == `v` + `__version__`, no `.dev` version, CHANGELOG has `## [version]` not marked unreleased; offline tests; `uv build`; `twine check --strict`; artifact; (2) testpypi: pypa/gh-action-pypi-publish@release/v1 to test.pypi.org/legacy, environment `testpypi`, `id-token: write`; (3) testpypi-install: setup-python 3.11 + pipx install `roman-explorer==version` from TestPyPI (deps from PyPI), 10 retries × 30 s for index lag, `roman --help` and `--version`, on ubuntu/macos/windows; (4) pypi: same publish action, environment `pypi`, `id-token: write`, only after (3). No token anywhere (invariant). One-time owner setup documented at the top of the workflow and in README "Releasing" (trusted publishers on PyPI/TestPyPI for aliothbl/opentelescope, workflow release.yml, environments testpypi/pypi).
Found: the sdist carried docs/ (SPEC evidence), .claude/, CI files: 9.5 MB → restricted with `[tool.hatch.build.targets.sdist] include` to src, tests, API.md, CHANGELOG.md, README.md, LICENSE, pyproject.toml (98 KB; hatchling always adds .gitignore); `test_sdist_contents` guards it (skips offline: hatchling not in the uv cache; passes with network). twine check --strict PASSED on both files locally.
Open for the user: the criterion's verify only checks the file; the real proof (a tag publishing to TestPyPI then PyPI) needs the owner's one-time setup and a release decision.
⎿ commit efd3485

## 2026-12-10 18:24 — [decision] Criterion 1 proven by a 0.1.0rc1 release from the branch

User 2026-12-10 18:23: "1" — option 1 of the 18:22 question: prove criterion 1 before close with a release candidate published from the branch: `__version__ = "0.1.0rc1"`, tag `v0.1.0rc1` → TestPyPI → install check on three OS → PyPI (a pre-release, not installed by default). Needs the owner's one-time setup (trusted publishers on PyPI/TestPyPI, GitHub environments testpypi/pypi). The workflow accepts, for a pre-release (aN/bN/rcN), the base version's changelog section still marked unreleased. Criterion 2 is marked by verify in the same run (CI 48626114558 green on three OS).
⎿ commit 560be4c

## 2026-12-10 18:32 — [decision] Feature docs, decisions and gotchas approved; close waits for the rc1 release

User 2026-12-10 18:30: "Pode ser" — approves all decision and gotcha candidates of 18:29 (DECs since-inclusive-utc, size-on-request, lazy-frozen-public-api in archive.md; install-test-two-modes, release-candidate-from-branch in cli.md; gotchas a–e). Written to docs/features/archive.md and cli.md with the Completed lines (R.7). `close --dry` → ready: YES, but close is NOT run yet: it would mark criterion 1 by the file check, and the user chose (18:23) to prove it with the 0.1.0rc1 publication. Remaining: owner creates the PyPI/TestPyPI pending publishers (user 18:29: "Chegando em casa os crio"); GitHub environments testpypi/pypi created by me via gh at 18:28 (deployment policy: tags v* only); then tag v0.1.0rc1 (user confirmation), watch release run, verify, close.
⎿ commit 86cd1ca+dirty · 2 files changed, 21 insertions(+)

## 2026-12-10 18:34 — [blocker] rc1 release: TestPyPI invalid-publisher, nothing uploaded

Tag v0.1.0rc1 (2289be6) pushed at 18:32 with the user's go ("publishers criados, pode mandar a tag"). Release run 48629417696: build success; "Publish to TestPyPI" failed with `invalid-publisher` (valid OIDC token, no matching publisher); install and PyPI jobs skipped. Nothing was uploaded anywhere: 0.1.0rc1 is still unused on TestPyPI and PyPI. Claims sent: repository aliothbl/opentelescope (owner id 14023930), workflow_ref .github/workflows/release.yml@refs/tags/v0.1.0rc1, environment testpypi — they match release.yml, so the TestPyPI pending publisher fields differ (likely repository `roman-explorer` instead of `opentelescope`, environment name, or workflow given as a path). Next: user fixes the publisher(s); then `gh run rerun 48629417696 --failed` (same tag, no new commit needed).
⎿ commit 2289be6

## 2026-12-10 20:27 — [discovery] rc1 install jobs pulled a squatted jmespath from TestPyPI (dependency confusion); workflow fixed

Rerun of release run 48629417696 (after the user created the TestPyPI pending publisher, environment "(Any)"): build and "Publish to TestPyPI" green, so roman-explorer 0.1.0rc1 is now on TestPyPI. The three "Install from TestPyPI" jobs failed and "Publish to PyPI" was skipped: nothing reached PyPI.

Cause (my bug in release.yml): `pipx install --index-url https://test.pypi.org/simple/ --pip-args "--extra-index-url https://pypi.org/simple/"` lets pip pick each dependency from either index. It took a `jmespath` sdist from TestPyPI (a name squatted there, not the real package). Its setup.py ran on the runners and tried to reach `cx-demo-test.website` (DNS failed: "Failed to resolve"). That is a dependency-confusion attack.

Exposure: ephemeral GitHub-hosted runners; that job has `contents: read` and no `id-token`, no secrets; GITHUB_TOKEN read-only and expires with the job. The publish jobs (id-token) never ran that code.

Fix (local, not pushed): download only roman-explorer from TestPyPI (`pip download --no-deps --only-binary=:all:`, so no code runs), `cmp` it with the build artifact, then `pipx install <wheel> --index-url https://pypi.org/simple/` (dependencies from PyPI only). 0.1.0rc1 cannot be uploaded to TestPyPI again (file names are permanent): the next attempt needs 0.1.0rc2 and a new tag — ask the user.
⎿ commit 60b7839+dirty · 1 file changed, 23 insertions(+), 6 deletions(-)

## 2026-12-10 20:29 — [decision] Retry as 0.1.0rc2 with the fixed install step

User 2026-12-10 20:28: "pode" — to the proposal: bump to 0.1.0rc2 (0.1.0rc1 is burned on TestPyPI), push the branch with the workflow fix (b0705ff), and once CI is green push tag v0.1.0rc2 (TestPyPI → install on 3 OS → PyPI). `__version__` and the CHANGELOG release-candidate line now say 0.1.0rc2; suite 460 passed, 1 skipped. Also suggested to the user: change the TestPyPI pending publisher's environment from "(Any)" to `testpypi` (not blocking).
⎿ commit b0705ff+dirty · 2 files changed, 2 insertions(+), 2 deletions(-)

## 2026-12-10 20:59 — [blocker] rc2: TestPyPI and install on 3 OS green; PyPI publish invalid-publisher

Release run 48653072538 (tag v0.1.0rc2, fb799ab, pushed 20:36 after CI green): build and TestPyPI publish green; the fixed install step passed on Windows at once. Ubuntu failed: its 10 retries all saw the stale TestPyPI index (only 0.1.0rc1), likely pip's HTTP cache re-serving the first answer: fixed for later tags with `--no-cache-dir` (9389fac, local). macOS was cancelled after ~15 min queued with no runner. `gh run rerun --failed` at 20:52: install green on ubuntu, macos and windows (the dependency-confusion fix works: our wheel only from TestPyPI, `cmp` against the build artifact, dependencies from PyPI).

"Publish to PyPI" then failed: `invalid-publisher` ("valid token, but no corresponding publisher"), sub `repo:aliothbl@.../opentelescope@1488940165:environment:pypi`. Nothing was uploaded to PyPI: 0.1.0rc2 is still free there. The pypi.org pending publisher is missing or its fields differ. Next: the user creates/fixes it on pypi.org (project roman-explorer, owner aliothbl, repository opentelescope, workflow release.yml, environment pypi); then `gh run rerun 48653072538 --failed` (only the PyPI job runs again).
⎿ commit 9389fac

## 2026-12-10 21:13 — [unblock] 0.1.0rc2 published on PyPI (release run 48653072538 green)

The PyPI pending publisher had the workflow typed as `elease.yml` (user pasted the page at 21:10); recreated by the user as release.yml. `gh run rerun 48653072538 --failed` at 21:11: "Publish to PyPI" green, so the whole run is green: build → TestPyPI → install from TestPyPI on ubuntu/macos/windows → PyPI.

Checked from here: https://pypi.org/pypi/roman-explorer/json lists 0.1.0rc2 with roman_explorer-0.1.0rc2-py3-none-any.whl and roman_explorer-0.1.0rc2.tar.gz; `uvx --refresh --from roman-explorer==0.1.0rc2 --index-url https://pypi.org/simple/ roman --version` → `roman-explorer 0.1.0rc2`. Criterion 1 proven by a real publication (user's 18:23 choice). Next: the user picks the next dev version, then close.
⎿ commit f377401

## 2026-12-10 21:14 — [decision] Next version 0.1.0.dev0; close the SPEC

User 2026-12-10 21:13 picked "0.1.0.dev0 (Recomendado)" for the version after the rc2 release: `__version__` back to 0.1.0.dev0 (sorts before 0.1.0rc2; the next step is 0.1.0 final; CHANGELOG keeps `## [0.1.0] — unreleased`). Suite 460 passed, 1 skipped. User 21:14: "aproveita e fecha a spec".
⎿ commit 1af2fe8+dirty · 1 file changed, 1 insertion(+), 1 deletion(-)

## 2026-12-10 21:15 — [completion] release-pypi delivered: 0.1.0rc2 on PyPI

All five criteria delivered. (1) 0.1.0rc2 published on PyPI by release.yml with Trusted Publishing (run 48653072538; checked with uvx from pypi.org). (2) pipx install test green on ubuntu/macos/windows in CI and in the release install check. (3) public API frozen and documented (API.md, SemVer, CHANGELOG, snapshot test). (4) `since` filter, inclusive UTC, every mission, in cache keys. (5) product size on request (`with_size` / `--with-size`). Version back to 0.1.0.dev0. User 21:15 approved gotchas: TestPyPI dependency confusion, pip index cache (cli.md). Not recorded (user did not pick them): pending-publisher edits, burned versions.
⎿ commit 0f34e27+dirty · 2 files changed, 8 insertions(+), 6 deletions(-)

## 2026-12-10 21:15 — [note] verify: 2/2 criteria passed (commit `a414990`)

- PASS: Tag `v*` publishes sdist and wheel to PyPI through Trusted …
- PASS: `pipx install roman-explorer` on a clean environment instal…
