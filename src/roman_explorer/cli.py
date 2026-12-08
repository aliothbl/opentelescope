"""The ``roman`` command line.

Task 1.0 skeleton: only ``--version``. The ``search``, ``download``, ``info``, ``preview``
and ``to-fits`` commands come in task 8.0.
"""

from __future__ import annotations

from typing import Annotated

import typer

from roman_explorer import __version__

app = typer.Typer(
    name="roman",
    help="Search, download, open, visualize and convert Roman WFI images.",
    no_args_is_help=True,
    add_completion=False,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"roman-explorer {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            help="Show the version and exit.",
            callback=_version_callback,
            is_eager=True,
        ),
    ] = False,
) -> None:
    """Search, download, open, visualize and convert Roman WFI images."""
