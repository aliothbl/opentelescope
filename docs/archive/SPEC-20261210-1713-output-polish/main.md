# SPEC-20261210-1713: output polish

**Status:** done
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-10 17:13
**Activated:** 2026-12-10 17:13
**Completed:** 2026-12-10 17:18
**Paused at:** —
**Final commit:** `6dc6b3e`
**Keywords:** plural, progress-bar, astroquery, matplotlib, set_bad, with_extremes, output
**Features:** archive, viz, cli
**Branch:** fix/output-polish
**Program:** —
**Workspace:** —
**Origin:** user at 2026-12-10 17:11 — "abre uma spec pra corrigir aqueles três detalhes" (the three out-of-scope details of SPEC-20261210-1711, its LOG 17:01); size M and base branch feat/mission-providers chosen by the user at 17:12; plan approved 17:13
**Summary:** Fix three output details seen in the mission-providers manual tests: correct plurals, one line per download on a terminal, and no matplotlib `set_bad` deprecation.

## Goal

The manual tests of SPEC-20261210-1711 showed three details in what users see: `1 rows` / `observation(s)`, two lines for each file downloaded on a terminal (our `info: downloading …` plus astroquery's progress-bar header `Downloading URL <long URL> to <our private .download-* folder> ...`), and 65 matplotlib `PendingDeprecationWarning`s for `Colormap.set_bad`. Fixing them keeps the output clean for people who are not Python users and keeps `viz` working when matplotlib removes `set_bad`.

## Scope

**IN:**
- Plurals: `archive._count(n, noun)` (`1 row` / `2 rows`) in the truncation warning of `archive` and `providers/mast.py`, in `wrote … to` and in the search summary (`1 observation` / `2 observations`) of the CLI.
- One line per download when the progress bar is shown: astroquery's bar header replaced by our label (`downloading <file> (<size>)`), our separate `downloading` log line skipped in that case.
- `viz`: `Colormap.set_bad` → `Colormap.with_extremes(bad=...)` (viz.py:94 and `_colormap`).

**OUT:**
- Other wording changes.
- Replacing astroquery's progress bar with our own.
- The numpy `do_format` RuntimeWarning in `test_viz` (raised inside numpy, not our call).

## Invariants

- NEVER call `download_file(verbose=False)` (buffers the whole file in memory — DEC-20261209-1620-per-file-download).
- NEVER print anything but the downloaded paths (and the bar on a terminal) to stdout: piped output stays clean.
- ALWAYS restore astroquery's `ProgressBarOrSpinner` and log level after each download attempt, also on errors.
- The PNG output stays pixel-identical (bad pixels keep the same color and alpha).

## Implementation

`archive._count(n, noun)` returns `f"{n} {noun}"` with a regular plural (`noun + "s"` unless n == 1); used by `archive._warn_if_truncated`, `providers/mast.py:_warn_if_truncated` and `cli.py` (search). The bar header is `msg` of `astropy.utils.console.ProgressBarOrSpinner`, built by `astroquery.query._download_file` (`f'Downloading URL {url} to {local_filepath} ...'`); `archive._astroquery_progress(show, label)` temporarily sets `astroquery.query.ProgressBarOrSpinner` to a subclass that replaces `msg` with `label` (skipped if astroquery no longer has that name), and `_fetch` logs `downloading …` only when the bar is hidden. `viz`: `colormap.with_extremes(bad=_color(bad_color))` and `cmap.with_extremes(bad=(0.0, 0.0, 0.0, 0.0))` (the default bad color is transparent black, so the result equals `set_bad(alpha=0.0)`).

### Data model

| Entity | Fields / change |
|---|---|
| — | no data change |

<!-- Alternatives: a logging filter on astroquery's logger — rejected: the header is the progress bar's message, not a log record. Our own progress bar polling the file size — rejected: a thread per download for a cosmetic change. Keeping our log line and shortening the bar header to the file name — rejected: still two lines per file. -->

## Risks

- astroquery renames or moves `query.ProgressBarOrSpinner` — mitigation: the patch is skipped (astroquery's own header comes back, nothing breaks) and a unit test asserting the attribute exists fails.
- The patch is process-wide while a download runs (like the existing log-level trick) — mitigation: restored in a `finally`; documented in the docstring.

## Success signals

- `roman search … --limit 1` then `roman download` on a terminal print `1 row`, `1 observation` and a single `downloading <file> (<size>)` line per file; `uv run pytest` shows no matplotlib `PendingDeprecationWarning`.

## Acceptance criteria

- [x] Counts read `1 row`/`2 rows` and `1 observation`/`2 observations` in the truncation warning (Roman and other MAST missions), `wrote … to` and the search summary (2026-12-10 17:17, commit `1782431`, verify: exit 0) | verify: `uv run pytest tests/test_archive.py tests/test_providers.py tests/test_cli.py -k "plural or truncat or observation"`
- [x] With the progress bar shown, a download prints one line per file (our label in the bar, no astroquery `Downloading URL` header, no separate `downloading` log line); without it, the `downloading` log line is unchanged; astroquery's class is restored after each download (2026-12-10 17:17, commit `1782431`, verify: exit 0) | verify: `uv run pytest tests/test_archive.py -k "progress"`
- [x] The viz and FITS tests raise no `PendingDeprecationWarning` from matplotlib and the PNGs are unchanged (2026-12-10 17:17, commit `1782431`, verify: exit 0) | verify: `uv run pytest tests/test_viz.py tests/test_fits_io.py -W error::PendingDeprecationWarning`
- [x] The whole offline suite, lint and types pass (2026-12-10 17:17, commit `1782431`, verify: exit 0) | verify: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run mypy src`
