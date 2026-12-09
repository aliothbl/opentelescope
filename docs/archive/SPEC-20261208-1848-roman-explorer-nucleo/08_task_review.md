# Review: Task 08 - `cli.py` — `roman` commands

**Reviewer:** AI Code Reviewer
**Date:** 2026-12-09
**Task file:** 08_task.md
**Review cycle:** 1/3
**Status:** APPROVED WITH OBSERVATIONS

## Summary

Task 8.0 adds a thin typer layer: the global callback (`--version`, `-v`, `--debug`, stderr logging with `<level>:` prefixes, restored on context close), an error translator (`RomanExplorerError`/`OSError` → `error: ...` with exit 1, library `ValueError` → usage error with exit 2), and the five commands `search`, `download`, `info`, `preview` and `to-fits`, with the options from the techspec table. `archive.search`/`archive.download` are used correctly: keyword arguments match the signatures, `progress` is tied to `sys.stdout.isatty()`, `InvalidDatasetId` (also a `ValueError`) is caught by the first `except` branch so it gives exit 1 before MAST is contacted, and astroquery's logger is never touched (task 06 L-4). `tests/test_cli.py` (33 tests) covers every item in 8.6 plus the `download → info → preview → to-fits` integration flow. The skeleton tests moved out of `test_config.py` cleanly.

All gates pass. The code is good, but CliRunner hides one real-process defect. In an installed `roman`, astropy's warnings-logging hook wraps the CLI's `showwarning`, so third-party astropy warnings reach the user without `--debug`, which contradicts the 16:11 decision (H-1). Two Mediums cover how errors are mapped to exit codes.

Verification run in this review:
- `uv run pytest tests/test_cli.py`: 33 passed.
- `uv run pytest`: 318 passed, 3 deselected (remote).
- `uv run mypy src`: no issues (10 files).
- `uv run ruff check .`: passed. `uv run ruff format --check .`: 25 files already formatted.
- Real-process probe (`tmp/review08_probe.py`, 18 cases via `python -c "from roman_explorer.cli import app; app()"` with `MAST_API_TOKEN` set). Exit codes and messages are correct for missing/non-ASDF/directory/L1 inputs and bad preview/search values, and the token never appears in the output. Shown with H-1 and M-1 below.
- Round trip `search -o` → `download --from` with the fake MAST (`tmp/review08_roundtrip.py`): works.

## Files Reviewed

| File | Status | Findings |
|------|--------|----------|
| src/roman_explorer/cli.py | ⚠️ Issues | 1 High, 2 Medium, 4 Low |
| tests/test_cli.py | ⚠️ Issues | 2 Low |
| tests/test_config.py | ✅ OK | 0 |

## Findings

### 🔴 Critical

No critical findings.

### 🟠 High

**H-1 — Third-party astropy warnings reach the user without `--debug` (real process only)** — `src/roman_explorer/cli.py:61-76` (`_configure_output`, line 70)

`_configure_output` sets `warnings.showwarning = _show_warning` before any astropy import, because `cli.py` imports astropy lazily inside the commands. When astropy is then imported, `astropy.logger` runs `log.enable_warnings_logging()` (`conf.log_warnings` defaults to `True`). That hook saves our function as `_showwarning_orig` and installs its own. From then on, every `AstropyWarning` is printed by astropy's logger. Confirmed in this review:

```
$ roman info l2.asdf          # exit 0, no --debug
WARNING: AstropyDeprecationWarning: The isiterable function is deprecated ... [gwcs.coordinate_frames]
(x4, also on preview/--size 0/--cmap errors)
```

This breaks the 16:11 decision ("third-party warnings only with `--debug`"). It also mixes an uppercase `WARNING:` astropy prefix with ours, and adds noise to `info`/`preview`/`to-fits` for every L2/L3 file with a gwcs. `RomanExplorerWarning` is still delivered, because astropy forwards non-astropy warnings to `_showwarning_orig`. The tests do not catch it, because in the pytest process astropy is imported before the CLI installs its hook.

Fix: import astropy's logger before installing the hook and turn its warnings capture off for the duration of the command:

```python
from astropy import log as astropy_log  # import first: its import installs a showwarning hook

def _configure_output(ctx, level):
    ...
    capturing = astropy_log.warnings_logging_enabled()
    if capturing:
        astropy_log.disable_warnings_logging()
    warnings.showwarning = _show_warning

    def restore() -> None:
        ...  # restore showwarning first, then:
        if capturing:
            astropy_log.enable_warnings_logging()
```

(Simply importing `astropy.logger` at the top of `cli.py` before the assignment would also work, but explicit disable/enable states the intent.) Add a regression test that runs the entry point in a `subprocess` (e.g. `sys.executable -c "from roman_explorer.cli import app; app()" info <l2>`) and asserts that `AstropyDeprecationWarning`/`WARNING:` does not appear in stderr without `--debug`. CliRunner cannot reproduce the import order.

### 🟡 Medium

**M-1 — File-content errors are reported as usage errors (exit 2, "Invalid value")** — `src/roman_explorer/cli.py:110-113` and `:229`

The blanket `except ValueError` covers more than argument values. `Table.read(from_, format="ascii.ecsv")` raises `ValueError`/`InconsistentTableError` for a malformed file. `archive._dataset_ids` raises `ValueError` for a table without the dataset column. Both are data errors, but the user gets the usage banner and exit 2. The second message also points to the Python API:

```
$ roman download --from nocol.ecsv   -> exit 2
Usage: roman download [OPTIONS] [ids]...
│ Invalid value: the table has no 'fileSetName' column: pass a table returned by search() │
```

The journal decision limits the ValueError → exit 2 mapping to "argument values". Fix: read and check the table in the command, and report data problems as `error:` with exit 1:

```python
if from_ is not None:
    try:
        products = Table.read(from_, format="ascii.ecsv")
    except ValueError as exc:
        raise _error(f"{from_}: not an ECSV table ({exc})") from None
    if archive._COLUMNS["dataset"] not in products.colnames:
        raise _error(f"{from_} has no dataset column; write it with 'roman search -o'")
```

Add a test for each case.

**M-2 — Unexpected exceptions still print a traceback by default** — `src/roman_explorer/cli.py:99-115`

Only `RomanExplorerError`, `OSError` and `ValueError` are translated. Any other exception escapes to typer's rich traceback without `--debug`: a `KeyError`/`RuntimeError` from astroquery or asdf internals not wrapped by the library, or a `MemoryError` on a large L3. FR-16 says "without a stack trace by default". Typer 0.29 has `pretty_exceptions_show_locals=False` by default, so the MAST token (a local in `archive._client`) is not exposed. I checked this; it is the reason this is not Critical. Fix: add a final branch

```python
except Exception as exc:
    if _state.debug:
        raise
    raise _error(f"unexpected {type(exc).__name__}: {exc} (rerun with --debug for the traceback)") from None
```

Re-raise typer's own exceptions before that branch, or they would be swallowed: in typer 0.29 (click vendored as `typer._click`), `typer.BadParameter` (raised inside `search`/`download`) derives from `typer.exceptions.TyperException`, while `typer.Exit` and `typer.Abort` derive from `RuntimeError`. Use `except (typer.exceptions.TyperException, typer.Exit, typer.Abort): raise`. Also consider `pretty_exceptions_show_locals=False` set explicitly in `typer.Typer(...)`, so a future typer default change cannot leak the token. Add one test with a fake raising `RuntimeError`.

### 🟢 Low

**L-1 — `--level` is a free `str` with `case_sensitive=False`** — `cli.py:167-169`, `:311-315`. `case_sensitive` only applies to choices or enums, so the option is ignored here, the help does not list the values, and `_level` needs a `type: ignore`. Use `click.Choice(["L1","L2","L3"], case_sensitive=False)` (typer `click_type=`) or a `str` Enum. Typer then validates with exit 2, and `_level` can go.

**L-2 — `restore()` assigns `logger.level` directly** — `cli.py:73`. Direct assignment bypasses `Logger.setLevel`, so the `isEnabledFor` cache is not cleared. Today the cache is cleared only by accident, through the following `setLevel` on `roman_explorer.archive`. Use `logger.setLevel(saved_level)`.

**L-3 — `search -o` overwrites silently** — `cli.py:194-195`. `to-fits` refuses to overwrite without `--overwrite`, but `search -o` replaces an existing ECSV. Either accept it (it is a cheap, regenerable file) and say so in the help ("overwritten if present"), or add `--overwrite` for consistency.

**L-4 — `_PrefixFormatter` drops `exc_info`** — `cli.py:57-58`. A `logger.exception(...)` in the library would lose its traceback even with `--debug`. Append `self.formatException(record.exc_info)` when `record.exc_info` is set and the level is DEBUG.

**L-5 — Test typing shortcuts** — `tests/test_cli.py:35-37` (`result: object` plus two `type: ignore`) and `:209-211` (`roman_files: object` plus `type: ignore[operator]`). Type them as `typer.testing.Result` (re-export of `click.testing.Result`) and `Callable[[str], Path]`. The `ignore`s then disappear.

**L-6 — Weak or missing assertions** — `tests/test_cli.py:75` checks only the first 10 characters of `DATASET` in stdout. Assert the full dataset IDs of both rows. Also, no test feeds the ECSV written by `search -o` into `download --from` (`test_from_table` builds its own table). It works (checked in `tmp/review08_roundtrip.py`), but a regression test would protect the main PRD flow, which depends on the ECSV `meta` round trip.

## ✅ Positive Highlights

- The error translator is small and correct. `InvalidDatasetId` (both `RomanExplorerError` and `ValueError`) gets exit 1 because of the branch order, and the test asserts that MAST was not contacted.
- Logging and `showwarning` state is saved and restored with `ctx.call_on_close`, and a test checks that no state leaks between invocations.
- The token is handled safely: astroquery's logger is never lowered, `--debug` uses `traceback.print_exc` (no locals), and no probe case printed the token.
- The `download` UX: paths only on stdout, one `info: downloading` line per file on stderr, and the progress bar only on a TTY, so `roman download ... | xargs` is clean.
- `to-fits -o` is taken as `str` so that a trailing `/` reaches `convert.to_fits` intact, with a test.
- The `search` guard (at least one filter) prevents a whole-mission scan and is tested with no MAST call.
- Good test coverage: `--help` for every command, usage errors (exit 2), MAST exhausted (retry warnings, then `error:`, no `Traceback`), `--debug` traceback, warning prefix without class noise, and the full download → info → preview → to-fits flow.

## Standards Compliance

Standards source: CLAUDE.md (English, stack), docs/CONSTITUTION.md, `[tool.ruff]`/mypy config in pyproject.toml, techspec "API Endpoints" and "Monitoring and Observability", journal decision 2026-12-09 16:11.

| Standard | Status |
|----------|--------|
| Project code conventions | ✅ |
| Lint / format (ruff) | ✅ |
| Typecheck (mypy src) | ✅ |
| Project language/runtime (Python 3.11+, English) | ✅ |
| FR-15 command/option table | ✅ |
| FR-16 help, exit codes, no traceback | ⚠️ (M-1 exit-code mapping, M-2 unexpected exceptions) |
| Logging/warnings policy (techspec + 16:11 decision) | ⚠️ (H-1) |
| Token never logged/printed | ✅ |
| Tests | ✅ (gaps L-6, H-1 regression test) |

## Recommendations

1. Fix H-1 (disable astropy's warnings capture while the CLI hook is installed) and add the subprocess regression test.
2. M-1: report a malformed `--from` table and a table without the dataset column as `error:` with exit 1, with CLI-oriented messages.
3. M-2: add a catch-all translator for unexpected exceptions (traceback only with `--debug`), and pin `pretty_exceptions_show_locals=False`.
4. L-1: use a `Choice` for `--level`. L-2: use `setLevel` in `restore`.
5. L-3 to L-6 as convenient (help text for `-o`, `exc_info` in the formatter, test typing, round-trip test).

## Verdict

APPROVED WITH OBSERVATIONS. There are no Critical findings and one isolated High. The CLI meets FR-15/FR-16 for every expected error path, uses `archive` correctly, and all gates are green. H-1 does not break functionality, but it contradicts a recorded design decision and shows up on every `info`/`preview`/`to-fits` run of the installed CLI. Fix it, with M-1 and M-2, before committing task 8.0.
