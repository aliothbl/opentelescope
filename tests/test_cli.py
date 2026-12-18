from __future__ import annotations

import logging
import os
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
import requests
from astropy.io import fits
from astropy.table import Table
from tenacity import wait_none
from typer.testing import CliRunner, Result

from opentelescope import __version__, archive
from opentelescope.cli import app

from .fakes import DATASET, DATASET_2, FakeMast, default_table

COMMANDS = ["search", "download", "info", "preview", "to-fits"]


@pytest.fixture(autouse=True)
def fake_mast(monkeypatch: pytest.MonkeyPatch) -> Iterator[type[FakeMast]]:
    FakeMast.reset()
    monkeypatch.setattr(archive, "MastMissions", FakeMast)
    monkeypatch.setattr(archive, "_wait", wait_none())
    yield FakeMast


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def _ok(result: Result) -> None:
    assert result.exit_code == 0, result.output


class TestGlobal:
    def test_version(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["--version"])
        _ok(result)
        assert __version__ in result.output

    def test_help_lists_commands(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["--help"])
        _ok(result)
        for command in COMMANDS:
            assert command in result.output

    @pytest.mark.parametrize("command", COMMANDS)
    def test_command_help(self, runner: CliRunner, command: str) -> None:
        result = runner.invoke(app, [command, "--help"])
        _ok(result)
        assert "Usage" in result.output

    def test_unknown_option_is_a_usage_error(self, runner: CliRunner) -> None:
        assert runner.invoke(app, ["info", "--bogus"]).exit_code == 2

    def test_logging_and_warnings_restored(self, runner: CliRunner, l2_path: Path) -> None:
        import warnings

        logger = logging.getLogger("opentelescope")
        before = (logger.handlers[:], logger.level, logger.propagate, warnings.showwarning)
        runner.invoke(app, ["-v", "info", str(l2_path)])
        after = (logger.handlers[:], logger.level, logger.propagate, warnings.showwarning)
        assert after == before


class TestSearch:
    def test_prints_table(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["search", "--program", "1004", "--filter", "f158"])
        _ok(result)
        assert DATASET.split("_")[0][:10] in result.stdout
        assert "2 observations" in result.stderr
        (query,) = FakeMast.queries
        assert query[archive._COLUMNS["filter"]] == "F158"

    def test_output_ecsv(self, runner: CliRunner, tmp_path: Path) -> None:
        out = tmp_path / "found.ecsv"
        _ok(runner.invoke(app, ["search", "--program", "1004", "-o", str(out)]))
        assert len(Table.read(out, format="ascii.ecsv")) == 2

    def test_no_results(self, runner: CliRunner) -> None:
        FakeMast.reset([default_table(0)])
        result = runner.invoke(app, ["search", "--program", "1004"])
        _ok(result)
        assert "no observations found" in result.stderr

    def test_requires_a_filter(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["search"])
        assert result.exit_code == 2
        assert not FakeMast.queries

    def test_invalid_value_is_a_usage_error(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["search", "--program", "1", "--radius", "2 deg"])
        assert result.exit_code == 2
        assert "radius" in result.output

    def test_mast_exhausted(self, runner: CliRunner) -> None:
        FakeMast.reset([requests.Timeout("slow")] * 5)
        result = runner.invoke(app, ["search", "--program", "1004"])
        assert result.exit_code == 1
        assert result.stderr.startswith("warning: MAST did not respond")
        assert "error: MAST did not respond after 5 attempts" in result.stderr
        assert "Traceback" not in result.output

    def test_debug_shows_traceback(self, runner: CliRunner) -> None:
        FakeMast.reset([requests.Timeout("slow")] * 5)
        result = runner.invoke(app, ["--debug", "search", "--program", "1004"])
        assert result.exit_code == 1
        assert "Traceback" in result.stderr
        assert "MastUnavailable" in result.stderr


class TestDownload:
    def test_ids(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["download", DATASET, DATASET_2])
        _ok(result)
        paths = result.stdout.split()
        assert [Path(p).parent.name for p in paths] == [DATASET, DATASET_2]
        assert all(Path(p).is_file() for p in paths)
        assert "info: downloading" in result.stderr  # one line per file, without -v

    def test_from_table(self, runner: CliRunner, tmp_path: Path) -> None:
        table = tmp_path / "found.ecsv"
        Table({archive._COLUMNS["dataset"]: [DATASET]}).write(table, format="ascii.ecsv")
        result = runner.invoke(app, ["download", "--from", str(table), "--dest", str(tmp_path)])
        _ok(result)
        assert Path(result.stdout.strip()).parent == tmp_path

    def test_invalid_id(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["download", "r123_bad"])
        assert result.exit_code == 1
        assert result.stderr.startswith("error: ")
        assert "Traceback" not in result.output
        assert not FakeMast.instances

    @pytest.mark.parametrize("args", [[], [DATASET, "--from", "t.ecsv"]])
    def test_ids_or_table(self, runner: CliRunner, args: list[str]) -> None:
        assert runner.invoke(app, ["download", *args]).exit_code == 2


class TestFiles:
    def test_info(self, runner: CliRunner, l2_path: Path) -> None:
        result = runner.invoke(app, ["info", str(l2_path)])
        _ok(result)
        assert "L2" in result.stdout

    def test_info_l1(self, runner: CliRunner, l1_path: Path) -> None:
        result = runner.invoke(app, ["info", str(l1_path)])
        _ok(result)
        assert "L1" in result.stdout

    def test_missing_file(self, runner: CliRunner, tmp_path: Path) -> None:
        result = runner.invoke(app, ["info", str(tmp_path / "nope.asdf")])
        assert result.exit_code == 1
        assert result.stderr.startswith("error: ")
        assert "Traceback" not in result.output

    def test_preview_png(self, runner: CliRunner, l2_path: Path, tmp_path: Path) -> None:
        out = tmp_path / "p.png"
        result = runner.invoke(app, ["preview", str(l2_path), "-o", str(out), "--size", "32"])
        _ok(result)
        assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    def test_preview_axes(self, runner: CliRunner, l2_path: Path, tmp_path: Path) -> None:
        out = tmp_path / "axes.png"
        _ok(runner.invoke(app, ["preview", str(l2_path), "-o", str(out), "--axes"]))
        assert out.stat().st_size > 0

    def test_preview_axes_creates_missing_folders(
        self, runner: CliRunner, l2_path: Path, tmp_path: Path
    ) -> None:
        # Feature review L-1: only the bare PNG path created the folder.
        out = tmp_path / "new" / "axes.png"
        _ok(runner.invoke(app, ["preview", str(l2_path), "-o", str(out), "--axes"]))
        assert out.stat().st_size > 0

    def test_search_plural_one_row(self, runner: CliRunner, tmp_path: Path) -> None:
        FakeMast.reset([default_table(1)])
        out = tmp_path / "found.ecsv"
        result = runner.invoke(app, ["search", "--program", "1", "--limit", "1", "-o", str(out)])
        _ok(result)
        assert "warning: the search returned 1 row, the limit" in result.stderr
        assert f"wrote 1 row to {out}" in result.stderr
        assert result.stderr.rstrip().endswith("1 observation")

    def test_search_at_the_limit_warns(self, runner: CliRunner) -> None:
        # The fake MAST answers 2 rows.
        result = runner.invoke(app, ["search", "--program", "1", "--limit", "2"])
        _ok(result)
        assert "warning: the search returned 2 rows, the limit" in result.stderr

    def test_preview_needs_output(self, runner: CliRunner, l2_path: Path) -> None:
        assert runner.invoke(app, ["preview", str(l2_path)]).exit_code == 2

    def test_preview_bad_stretch(self, runner: CliRunner, l2_path: Path, tmp_path: Path) -> None:
        result = runner.invoke(
            app, ["preview", str(l2_path), "-o", str(tmp_path / "x.png"), "--stretch", "wavy"]
        )
        assert result.exit_code == 2
        assert "stretch" in result.output

    def test_to_fits(self, runner: CliRunner, l2_path: Path, tmp_path: Path) -> None:
        out = tmp_path / "out.fits"
        result = runner.invoke(app, ["to-fits", str(l2_path), "-o", str(out)])
        _ok(result)
        assert Path(result.stdout.strip()) == out
        with fits.open(out) as hdul:
            assert [h.name for h in hdul] == ["PRIMARY", "SCI", "ERR", "DQ"]

    def test_to_fits_into_new_directory(
        self, runner: CliRunner, l2_path: Path, tmp_path: Path
    ) -> None:
        result = runner.invoke(app, ["to-fits", str(l2_path), "-o", f"{tmp_path}/new/"])
        _ok(result)
        assert Path(result.stdout.strip()).parent == tmp_path / "new"

    def test_to_fits_refuses_overwrite(
        self, runner: CliRunner, l2_path: Path, tmp_path: Path
    ) -> None:
        out = tmp_path / "out.fits"
        out.write_bytes(b"x")
        result = runner.invoke(app, ["to-fits", str(l2_path), "-o", str(out)])
        assert result.exit_code == 1
        assert result.stderr.startswith(f"error: {out} already exists")
        assert "--overwrite" in result.stderr
        _ok(runner.invoke(app, ["to-fits", str(l2_path), "-o", str(out), "--overwrite"]))

    def test_library_warning_has_prefix(
        self, runner: CliRunner, roman_files: Callable[[str], Path], tmp_path: Path
    ) -> None:
        nowcs = roman_files("l2_nowcs")
        result = runner.invoke(app, ["to-fits", str(nowcs), "-o", str(tmp_path / "n.fits")])
        _ok(result)
        assert "warning: " in result.stderr
        assert "WCS" in result.stderr
        assert "NoWcsWarning" not in result.stderr  # message only, no class/file noise


def test_download_info_preview_to_fits_flow(
    runner: CliRunner, l2_path: Path, tmp_path: Path
) -> None:
    FakeMast.files = {DATASET: {f"{DATASET}_cal.asdf": l2_path.read_bytes()}}
    result = runner.invoke(app, ["download", DATASET])
    _ok(result)
    downloaded = result.stdout.strip()
    _ok(runner.invoke(app, ["info", downloaded]))
    _ok(runner.invoke(app, ["preview", downloaded, "-o", str(tmp_path / "f.png")]))
    result = runner.invoke(app, ["to-fits", downloaded, "-o", str(tmp_path / "f.fits")])
    _ok(result)
    assert (tmp_path / "f.fits").is_file()


def test_search_output_feeds_download_from(runner: CliRunner, tmp_path: Path) -> None:
    table = tmp_path / "found.ecsv"
    FakeMast.reset([Table({archive._COLUMNS["dataset"]: [DATASET, DATASET_2]})])
    _ok(runner.invoke(app, ["search", "--program", "1", "-o", str(table)]))
    result = runner.invoke(app, ["download", "--from", str(table)])
    _ok(result)
    assert [Path(p).parent.name for p in result.stdout.split()] == [DATASET, DATASET_2]


class TestReviewFixes:
    """Task 08 review cycle 1 findings."""

    def test_level_choices(self, runner: CliRunner) -> None:
        _ok(runner.invoke(app, ["search", "--program", "1", "--level", "l3"]))
        assert FakeMast.queries[0][archive._COLUMNS["level"]] == "3"
        assert runner.invoke(app, ["search", "--program", "1", "--level", "L4"]).exit_code == 2

    def test_download_level(self, runner: CliRunner) -> None:
        uncal = f"{DATASET}_uncal.asdf"
        FakeMast.files = {DATASET: {f"{DATASET}_cal.asdf": b"cal", uncal: b"raw"}}
        result = runner.invoke(app, ["download", DATASET, "--level", "l1"])
        _ok(result)
        assert Path(result.stdout.strip()).name == uncal

    def test_search_output_not_overwritten(self, runner: CliRunner, tmp_path: Path) -> None:
        out = tmp_path / "found.ecsv"
        out.write_text("keep")
        result = runner.invoke(app, ["search", "--program", "1", "-o", str(out)])
        assert result.exit_code == 1
        assert "already exists; use --overwrite" in result.stderr
        assert out.read_text() == "keep"
        assert not FakeMast.queries  # checked before asking MAST
        _ok(runner.invoke(app, ["search", "--program", "1", "-o", str(out), "--overwrite"]))
        assert len(Table.read(out, format="ascii.ecsv")) == 2

    def test_search_output_creates_missing_folders(self, runner: CliRunner, tmp_path: Path) -> None:
        # BUG-01: failed with "[Errno 2] No such file or directory" (preview/to-fits create it).
        out = tmp_path / "new" / "deeper" / "found.ecsv"
        _ok(runner.invoke(app, ["search", "--program", "1", "-o", str(out)]))
        assert len(Table.read(out, format="ascii.ecsv")) == 2

    def test_malformed_from_table_is_an_error_not_usage(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        bad = tmp_path / "bad.ecsv"
        bad.write_text("# %ECSV 1.0\nnot a table\n")
        result = runner.invoke(app, ["download", "--from", str(bad)])
        assert result.exit_code == 1
        assert result.stderr.startswith(f"error: cannot read {bad} as an ECSV table")
        assert "Usage" not in result.output

    def test_from_table_without_dataset_column(self, runner: CliRunner, tmp_path: Path) -> None:
        table = tmp_path / "other.ecsv"
        Table({"foo": [1]}).write(table, format="ascii.ecsv")
        result = runner.invoke(app, ["download", "--from", str(table)])
        assert result.exit_code == 1
        assert "use a table written by 'opentelescope search -o'" in result.stderr
        assert not FakeMast.instances

    def test_missing_from_file(self, runner: CliRunner, tmp_path: Path) -> None:
        result = runner.invoke(app, ["download", "--from", str(tmp_path / "nope.ecsv")])
        assert result.exit_code == 1
        assert result.stderr.startswith("error: ")

    def test_unexpected_error_has_no_traceback(
        self, runner: CliRunner, monkeypatch: pytest.MonkeyPatch, l2_path: Path
    ) -> None:
        import opentelescope.io as rio

        def boom(path: object) -> None:
            raise ZeroDivisionError("bug")

        monkeypatch.setattr(rio, "summary", boom)
        result = runner.invoke(app, ["info", str(l2_path)])
        assert result.exit_code == 1
        assert "error: unexpected error (ZeroDivisionError: bug); run with --debug" in result.stderr
        assert "Traceback" not in result.output
        result = runner.invoke(app, ["--debug", "info", str(l2_path)])
        assert result.exit_code == 1
        assert "Traceback" in result.stderr

    def test_log_records_keep_their_traceback(self) -> None:
        from opentelescope.cli import _PrefixFormatter

        try:
            raise ValueError("inner")
        except ValueError:
            record = logging.LogRecord("x", logging.ERROR, "f", 1, "outer", None, sys.exc_info())
        text = _PrefixFormatter().format(record)
        assert text.startswith("error: outer\nTraceback")
        assert "ValueError: inner" in text


def _roman(*args: str, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    """Run the installed ``opentelescope`` script in a fresh process (astropy not yet imported)."""
    script = Path(sys.executable).parent / "opentelescope"
    env = {**os.environ, "XDG_CACHE_HOME": str(tmp_path / "xdg")}
    env.pop("MAST_API_TOKEN", None)
    return subprocess.run(
        [str(script), *args], capture_output=True, text=True, env=env, timeout=120, check=False
    )


@pytest.mark.parametrize("command", ["info", "to-fits"])
def test_real_process_hides_third_party_warnings(
    command: str, l2_path: Path, tmp_path: Path
) -> None:
    # In a fresh process astropy is imported inside the command and wraps showwarning;
    # CliRunner cannot reproduce that (astropy is already loaded in the test process).
    args = [command, str(l2_path)]
    if command == "to-fits":
        args += ["-o", str(tmp_path / "out.fits")]
    done = _roman(*args, tmp_path=tmp_path)
    assert done.returncode == 0, done.stderr
    assert "AstropyDeprecationWarning" not in done.stderr
    assert "WARNING:" not in done.stderr


def test_real_process_shows_our_warnings(
    roman_files: Callable[[str], Path], tmp_path: Path
) -> None:
    done = _roman(
        "to-fits", str(roman_files("l2_nowcs")), "-o", str(tmp_path / "n.fits"), tmp_path=tmp_path
    )
    assert done.returncode == 0, done.stderr
    assert "warning: " in done.stderr
    assert "WCS" in done.stderr


class TestMissions:
    def test_missions_command(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["missions"])
        _ok(result)
        assert "jwst" in result.output and "available" in result.output
        assert "gaia" in result.output and "planned" in result.output

    def test_search_mission_jwst(self, runner: CliRunner, tmp_path: Path) -> None:
        FakeMast.outcomes = [
            Table(
                {
                    "fileSetName": ["jw01345-o001_t021_nircam_clear-f200w"],
                    "program": [1345],
                    "instrume": ["NIRCAM"],
                    "opticalElements": ["F200W;CLEAR"],
                    "productLevel": ["3"],
                }
            )
        ]
        out = tmp_path / "found.ecsv"
        result = runner.invoke(
            app,
            [
                "search",
                "--mission",
                "jwst",
                "--instrument",
                "nircam",
                "--level",
                "L3",
                "-o",
                str(out),
            ],
        )
        _ok(result)
        assert "jw01345-o001_t021_nircam_clear-f200w" in result.output
        assert FakeMast.instances[-1].mission == "jwst"
        assert Table.read(out, format="ascii.ecsv").meta["opentelescope"]["mission"] == "jwst"

    def test_download_mission_from_table(self, runner: CliRunner, tmp_path: Path) -> None:
        dataset = "jw01345-o001_t021_nircam_clear-f200w"
        FakeMast.outcomes = [
            Table({"fileSetName": [dataset], "program": [1345], "productLevel": ["3"]})
        ]
        out = tmp_path / "found.ecsv"
        _ok(
            runner.invoke(
                app,
                [
                    "search",
                    "--mission",
                    "jwst",
                    "--program",
                    "1345",
                    "--level",
                    "L3",
                    "-o",
                    str(out),
                ],
            )
        )
        name = f"{dataset}_i2d.fits"
        FakeMast.files[dataset] = {name: b"x" * 100}
        FakeMast.product_lists[dataset] = Table(
            {"filename": [name], "uri": [f"mast/{dataset}/{name}"], "size": [100]}
        )
        result = runner.invoke(app, ["download", "--from", str(out), "--dest", str(tmp_path)])
        _ok(result)
        assert name in result.output

    def test_default_mission_stays_roman(self, runner: CliRunner) -> None:
        _ok(runner.invoke(app, ["search", "--program", "1"]))
        assert FakeMast.instances[-1].mission == "roman_wfi"

    def test_planned_mission_is_an_error(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["search", "--mission", "gaia", "--program", "1"])
        assert result.exit_code == 1
        assert "planned" in result.output


# --- since and with_size (SPEC-20261209-0845-release-pypi) ----------------------------------


class TestSearchSinceAndSize:
    def test_search_since(self, runner: CliRunner) -> None:
        table = default_table(2)
        table[archive._COLUMNS["date"]] = ["2026-10-01T00:00:00", "2026-11-09T11:58:00.517"]
        FakeMast.reset([table])
        result = runner.invoke(app, ["search", "--program", "1", "--since", "2026-11-01"])
        _ok(result)
        (query,) = FakeMast.queries
        assert query[archive._COLUMNS["date"]] == ">=2026-11-01T00:00:00"
        assert "obs_date" in result.stdout and "2026-11-09T11:58:00" in result.stdout
        assert "1 observation" in result.stderr

    def test_search_since_invalid_is_a_usage_error(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["search", "--program", "1", "--since", "last week"])
        assert result.exit_code == 2
        assert "since must be" in result.output
        assert FakeMast.queries == []

    def test_search_with_size(self, runner: CliRunner, tmp_path: Path) -> None:
        out = tmp_path / "found.ecsv"
        result = runner.invoke(app, ["search", "--program", "1", "--with-size", "-o", str(out)])
        _ok(result)
        assert "size_bytes" in result.stdout and "1024" in result.stdout
        assert list(Table.read(out, format="ascii.ecsv")["size_bytes"]) == [1024, 1024]

    def test_search_without_size_makes_no_product_request(self, runner: CliRunner) -> None:
        result = runner.invoke(app, ["search", "--program", "1"])
        _ok(result)
        assert FakeMast.product_queries == []
        assert "size_bytes" not in result.stdout
