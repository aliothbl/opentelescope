"""The ``opentelescope`` command line (FR-15, FR-16).

A thin layer over the public functions: ``search``, ``download``, ``info``, ``preview``
and ``to-fits``. Errors of the package become ``error: <message>`` on stderr with exit
code 1 (``--debug`` adds the traceback); usage errors exit with code 2. Messages carry a
textual prefix (``error:``, ``warning:``) and never rely on color.

Logging goes to stderr: WARNING by default, INFO with ``-v``, DEBUG with ``--debug``. Only
the ``opentelescope`` loggers are configured; astroquery's logger is left alone (at
DEBUG it would print request headers, including the MAST token cookie).
"""

from __future__ import annotations

import functools
import logging
import sys
import traceback
import warnings
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Any, TypeVar

import typer

from opentelescope import __version__
from opentelescope.errors import OpenTelescopeError, OpenTelescopeWarning

app = typer.Typer(
    name="opentelescope",
    help="Search, download, open, visualize and convert Roman WFI images (and JWST/Hubble).",
    no_args_is_help=True,
    add_completion=False,
    # never print local variables in a traceback (they may hold the MAST token)
    pretty_exceptions_show_locals=False,
)


class Level(StrEnum):
    """Product level choices for ``opentelescope search --level``."""

    L1 = "L1"
    L2 = "L2"
    L3 = "L3"


logger = logging.getLogger("opentelescope")

#: Columns shown by ``opentelescope search`` (logical names of ``archive._COLUMNS``) when present.
_SHOWN = ("dataset", "program", "filter", "level")

_F = TypeVar("_F", bound=Callable[..., Any])


class _State:
    debug = False


_state = _State()


# --- Output ------------------------------------------------------------------------------


class _PrefixFormatter(logging.Formatter):
    """``warning: message`` (lowercase level name as a textual prefix)."""

    def format(self, record: logging.LogRecord) -> str:
        text = f"{record.levelname.lower()}: {record.getMessage()}"
        if record.exc_info:
            text += "\n" + self.formatException(record.exc_info)
        return text


def _configure_output(ctx: typer.Context, level: int, *, debug: bool) -> None:
    """Route our logs and warnings to stderr for this command; undone when it ends.

    Third-party warnings are *filtered out* (not just hidden by our ``showwarning``):
    astropy and astroquery wrap ``warnings.showwarning`` when they are imported, which
    happens lazily inside the commands, and their wrapper prints astropy warnings itself.
    A filter acts before any ``showwarning``, so they never reach the user without
    ``--debug``.
    """
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(_PrefixFormatter())
    saved = (logger.handlers[:], logger.level, logger.propagate)
    archive_logger = logging.getLogger("opentelescope.archive")
    archive_level = archive_logger.level
    logger.handlers[:] = [handler]
    logger.setLevel(level)
    logger.propagate = False
    ctx.with_resource(warnings.catch_warnings())  # filters and showwarning restored at close
    if not debug:
        warnings.simplefilter("ignore")
        warnings.filterwarnings("default", category=OpenTelescopeWarning)
    warnings.showwarning = _show_warning

    def restore() -> None:
        logger.handlers[:] = saved[0]
        logger.setLevel(saved[1])
        logger.propagate = saved[2]
        archive_logger.setLevel(archive_level)

    ctx.call_on_close(restore)


def _show_warning(
    message: Warning | str,
    category: type[Warning],
    filename: str,
    lineno: int,
    file: Any = None,
    line: str | None = None,
) -> None:
    """Our warnings as ``warning: ...``; others (``--debug`` only) with their origin."""
    if issubclass(category, OpenTelescopeWarning):
        typer.echo(f"warning: {message}", err=True)
    else:
        typer.echo(f"warning: {category.__name__}: {message} ({filename}:{lineno})", err=True)


def _error(message: str) -> typer.Exit:
    typer.echo(f"error: {message}", err=True)
    return typer.Exit(1)


def _handle_errors(func: _F) -> _F:
    """Turn every error into an ``error:`` message without a traceback (FR-16).

    Package and file-system errors → exit 1; invalid argument values rejected by the
    library (``ValueError``) → usage error, exit 2; anything else → exit 1 naming the
    exception. ``--debug`` prints the traceback first. typer/click's own exceptions
    (``Exit``, ``Abort``, usage errors) pass through untouched.
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except (typer.Exit, typer.Abort, typer.TyperException):  # incl. usage errors
            raise
        except (OpenTelescopeError, OSError) as exc:
            _traceback()
            raise _error(str(exc) or type(exc).__name__) from None
        except ValueError as exc:  # invalid argument values caught by the library
            _traceback()
            raise typer.BadParameter(str(exc)) from None
        except Exception as exc:
            _traceback()
            detail = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
            raise _error(f"unexpected error ({detail}); run with --debug for details") from None

    return wrapper  # type: ignore[return-value]


def _traceback() -> None:
    if _state.debug:
        traceback.print_exc(file=sys.stderr)


# --- Global options ----------------------------------------------------------------------


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"opentelescope {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            help="Show the version and exit.",
            callback=_version_callback,
            is_eager=True,
        ),
    ] = False,
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Show progress messages (INFO).")
    ] = False,
    debug: Annotated[
        bool, typer.Option("--debug", help="Show debug messages and error tracebacks.")
    ] = False,
) -> None:
    """Search, download, open, visualize and convert Roman WFI images."""
    _state.debug = debug
    level = logging.DEBUG if debug else logging.INFO if verbose else logging.WARNING
    _configure_output(ctx, level, debug=debug)


# --- Commands ----------------------------------------------------------------------------


@app.command()
@_handle_errors
def search(
    target: Annotated[
        str | None, typer.Option(help="Object name resolved by MAST, e.g. M31.")
    ] = None,
    ra: Annotated[float | None, typer.Option(help="Right ascension (ICRS, degrees).")] = None,
    dec: Annotated[float | None, typer.Option(help="Declination (ICRS, degrees).")] = None,
    radius: Annotated[
        str, typer.Option(help="Search radius, e.g. '3 arcmin' (at most 30 arcmin).")
    ] = "3 arcmin",
    program: Annotated[
        int | None, typer.Option(help="Program (proposal) number, e.g. 1006.")
    ] = None,
    filter: Annotated[
        str | None, typer.Option("--filter", help="Filter, e.g. F158 (Roman), F200W (JWST).")
    ] = None,
    mission: Annotated[
        str, typer.Option(help="Mission: roman, jwst or hst (see 'opentelescope missions').")
    ] = "roman",
    instrument: Annotated[
        str | None, typer.Option(help="Instrument, e.g. NIRCAM (JWST) or ACS (Hubble).")
    ] = None,
    level: Annotated[Level, typer.Option(help="Product level.", case_sensitive=False)] = Level.L2,
    limit: Annotated[int, typer.Option(help="Maximum number of rows.")] = 5000,
    since: Annotated[
        str | None,
        typer.Option(
            help="Only observations that started on or after this date (UTC), "
            "e.g. 2026-11-01 or 2026-11-01T12:00:00.",
            show_default=False,
        ),
    ] = None,
    with_size: Annotated[
        bool,
        typer.Option(
            "--with-size",
            help="Add the science file size (size_bytes); one extra MAST request per row.",
        ),
    ] = False,
    refresh: Annotated[
        bool, typer.Option("--refresh", help="Ignore the 24 h search cache.")
    ] = False,
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write the full table as ECSV.")
    ] = None,
    overwrite: Annotated[
        bool, typer.Option("--overwrite", help="Replace an existing --output file.")
    ] = False,
) -> None:
    """Search observations at MAST (Roman WFI by default; --mission for JWST or Hubble)."""
    from opentelescope import archive, providers

    selected = providers.get_mission(mission)
    if target is None and ra is None and program is None and filter is None and instrument is None:
        raise typer.BadParameter(
            "give at least one of --target, --ra/--dec, --program, --filter or --instrument"
        )
    if output is not None and output.exists() and not overwrite:
        raise _error(f"{output} already exists; use --overwrite")
    table = providers.search(
        selected.name,
        instrument=instrument,
        target=target,
        ra=ra,
        dec=dec,
        radius=radius,
        program=program,
        filter=filter,
        level=level.value,
        limit=limit,
        since=since,
        with_size=with_size,
        refresh=refresh,
    )
    if output is not None:
        # Like preview and to-fits, create the output folder (BUG-01).
        output.parent.mkdir(parents=True, exist_ok=True)
        table.write(output, format="ascii.ecsv", overwrite=True)
        typer.echo(f"wrote {archive._count(len(table), 'row')} to {output}", err=True)
    if len(table) == 0:
        typer.echo("no observations found", err=True)
        return
    columns = archive._COLUMNS if selected.name == "roman" else selected.columns
    names = [columns[name] for name in (*_SHOWN, "instrument") if name in columns]
    if since is not None:
        names.append(archive.OBS_DATE_COLUMN)
    if with_size:
        names.append(archive.SIZE_COLUMN)
    shown = [name for name in names if name in table.colnames] or table.colnames
    for line in table[shown].pformat(max_lines=-1, max_width=-1):
        typer.echo(line)
    typer.echo(archive._count(len(table), "observation"), err=True)


@app.command()
@_handle_errors
def download(
    ids: Annotated[
        list[str] | None, typer.Argument(help="Dataset IDs to download.", show_default=False)
    ] = None,
    from_: Annotated[
        Path | None,
        typer.Option("--from", help="ECSV table written by 'opentelescope search -o'."),
    ] = None,
    dest: Annotated[
        Path | None, typer.Option(help="Directory for the files (default: the cache).")
    ] = None,
    level: Annotated[
        Level | None,
        typer.Option(
            help="Level to download (default: from the table; for IDs, L3 for skycell "
            "mosaics, L2 otherwise).",
            case_sensitive=False,
            show_default=False,
        ),
    ] = None,
    mission: Annotated[
        str | None,
        typer.Option(
            help="Mission of the IDs: roman, jwst or hst (default: the table's, else roman).",
            show_default=False,
        ),
    ] = None,
) -> None:
    """Download the science file of datasets (Roman L2 _cal, L3 _coadd, L1 _uncal;
    JWST _cal/_i2d/_uncal; Hubble _flc or _flt/_drc or _drz/_raw)."""
    from astropy.table import Table

    from opentelescope import archive, providers

    if bool(ids) == (from_ is not None):
        raise typer.BadParameter("give dataset IDs or --from TABLE, not both or neither")
    products: Table | list[str] = list(ids or [])
    chosen = mission
    if from_ is not None:
        if chosen is None:
            chosen = _table_mission(from_)
        selected = providers.get_mission(chosen or "roman")
        dataset_column = (
            archive._COLUMNS["dataset"] if selected.name == "roman" else selected.columns["dataset"]
        )
        products = _read_search_table(from_, dataset_column)
    selected = providers.get_mission(chosen or "roman")
    # one line per file on stderr, even without -v
    archive_logger = logging.getLogger("opentelescope.archive")
    if archive_logger.getEffectiveLevel() > logging.INFO:
        archive_logger.setLevel(logging.INFO)
    # astroquery's progress bar goes to stdout: only on a terminal, so that the printed
    # paths stay clean when piped.
    files = providers.download(
        selected.name,
        products,
        dest,
        level=None if level is None else level.value,
        progress=sys.stdout.isatty(),
    )
    for path in files:
        typer.echo(str(path))


@app.command()
@_handle_errors
def info(
    file: Annotated[
        Path, typer.Argument(help="Roman ASDF file (L1, L2 or L3) or JWST/Hubble FITS.")
    ],
) -> None:
    """Show the level, filter, detector, exposure time, center and size of a file."""
    from opentelescope.io import summary

    typer.echo(str(summary(file)))


@app.command()
@_handle_errors
def preview(
    file: Annotated[Path, typer.Argument(help="Roman L2/L3 ASDF file or JWST/Hubble FITS image.")],
    output: Annotated[Path, typer.Option("--output", "-o", help="PNG file to write.")],
    stretch: Annotated[str, typer.Option(help="Stretch: asinh, linear, log or sqrt.")] = "asinh",
    pmin: Annotated[float, typer.Option(help="Lower percentile of the scale.")] = 0.5,
    pmax: Annotated[float, typer.Option(help="Upper percentile of the scale.")] = 99.5,
    cmap: Annotated[str, typer.Option(help="Matplotlib colormap.")] = "gray",
    size: Annotated[
        int, typer.Option(help="Largest side of the PNG without axes, in pixels.")
    ] = 2048,
    axes: Annotated[
        bool,
        typer.Option(
            "--axes/--no-axes",
            help="Figure with RA/Dec axes and colorbar, or the bare image (default).",
        ),
    ] = False,
) -> None:
    """Write a PNG preview of an image."""
    from opentelescope import viz
    from opentelescope.io import open_image

    image = open_image(file)
    if axes:
        figure = viz.preview(image, stretch=stretch, percentiles=(pmin, pmax), cmap=cmap)
        output.parent.mkdir(parents=True, exist_ok=True)  # as save_png, to-fits and search -o
        figure.savefig(output, dpi=150, bbox_inches="tight")
        path = output
    else:
        path = viz.save_png(
            image, output, size=size, stretch=stretch, percentiles=(pmin, pmax), cmap=cmap
        )
    typer.echo(str(path))


@app.command("to-fits")
@_handle_errors
def to_fits(
    file: Annotated[Path, typer.Argument(help="Roman L2 or L3 ASDF file.")],
    # str, not Path: a trailing "/" (output directory) must reach to_fits intact
    output: Annotated[
        str | None,
        typer.Option(
            "--output",
            "-o",
            help="FITS file, or directory (existing or ending in /); default: next to FILE.",
        ),
    ] = None,
    overwrite: Annotated[
        bool, typer.Option("--overwrite", help="Replace an existing output file.")
    ] = False,
) -> None:
    """Convert an image to FITS (SCI, ERR, DQ) with its WCS."""
    from opentelescope.convert import to_fits as convert

    typer.echo(str(convert(file, output, overwrite=overwrite)))


@app.command()
@_handle_errors
def missions() -> None:
    """List the telescopes (missions) and whether each one is available yet."""
    from opentelescope import providers

    rows = [
        (m.name, "available" if m.available else "planned", m.archive, m.title, m.description)
        for m in providers.missions()
    ]
    widths = [max(len(row[i]) for row in rows) for i in range(4)]
    for row in rows:
        cells = [cell.ljust(width) for cell, width in zip(row[:4], widths, strict=True)]
        typer.echo("  ".join([*cells, row[4]]))


def _table_mission(path: Path) -> str | None:
    """The mission recorded by ``opentelescope search -o`` in an ECSV table, if any."""
    from astropy.table import Table

    try:
        meta = Table.read(path, format="ascii.ecsv").meta
    except Exception:
        return None  # _read_search_table reports the problem
    value = meta.get("opentelescope", {}).get("mission")
    return str(value) if value else None


def _read_search_table(path: Path, dataset_column: str) -> Any:
    """The table saved by ``opentelescope search -o``; a bad file exits 1, not 2 (usage)."""
    from astropy.table import Table

    try:
        table = Table.read(path, format="ascii.ecsv")
    except OSError:
        raise
    except Exception as exc:
        raise _error(f"cannot read {path} as an ECSV table ({type(exc).__name__}: {exc})") from None
    if dataset_column not in table.colnames:
        raise _error(
            f"{path} has no {dataset_column!r} column: "
            "use a table written by 'opentelescope search -o'"
        )
    return table
