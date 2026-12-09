"""Tests against the real MAST (FR-17): run by hand with ``uv run pytest -m remote``.

They are excluded from the default suite (``addopts = -m 'not remote'``) and are the only
tests allowed to open sockets. They check the assumptions the offline suite cannot:

* the ``roman_wfi`` column names in ``archive._COLUMNS`` exist (the column list is saved
  to ``tests/data/roman_wfi_columns.json`` for reference);
* a real L2 search (the first of ``PROGRAMS`` with public data) works and returns dataset
  IDs ``ids`` can parse;
* one real calibrated exposure (about 200 MB) downloads, opens and converts to FITS.

If none of ``PROGRAMS`` has public L2 data, the search tests skip with that reason, but
only after a query without the level filter also comes back empty: rows there mean the
level value sent to MAST is wrong, and the tests fail instead of skipping.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from astropy.io import fits
from astropy.table import Table

from roman_explorer import archive
from roman_explorer.config import Settings
from roman_explorer.convert import to_fits
from roman_explorer.ids import parse_id
from roman_explorer.io import open_image

pytestmark = pytest.mark.remote

#: On 2026-12-09 program 1006 was the only one with public L2 exposures (1004, the PRD's
#: first choice for the manual test, had none); the manual test now uses 1006 too.
PROGRAMS = (1006, 1004)
COLUMNS_FIXTURE = Path(__file__).parent.parent / "data" / "roman_wfi_columns.json"


@pytest.fixture(scope="module")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    return Settings(cache_dir=tmp_path_factory.mktemp("remote-cache"), retries=3)


@pytest.fixture(scope="module")
def found(settings: Settings) -> Table:
    for program in PROGRAMS:
        table = archive.search(program=program, level="L2", limit=5, settings=settings)
        if len(table) > 0:
            print(f"\nusing program {program}: {len(table)} L2 datasets")
            return table
        print(f"\nprogram {program}: no public L2 data")
    # Tell "no public data" from "a wrong filter value" (e.g. level "L2" instead of "2").
    for program in PROGRAMS:
        with archive._socket_timeout(settings.timeout):
            client = archive._client(settings)
            rows: Any = client.query_criteria(**{archive._COLUMNS["program"]: program}, limit=5)
        assert len(rows) == 0, (
            f"program {program} has {len(rows)} rows without the level filter but none at L2: "
            f"check archive._LEVEL_VALUES against the {archive._COLUMNS['level']!r} column"
        )
    pytest.skip(f"MAST has no public L2 data for programs {PROGRAMS}")


def test_column_names(settings: Settings) -> None:
    # Building the client and get_column_list (a plain requests.get without a timeout in
    # astroquery 0.4.12) both run under the socket timeout, as in archive.search.
    with archive._socket_timeout(settings.timeout):
        client = archive._client(settings)
        columns: Any = client.get_column_list()
    rows = [{"name": str(row["name"]), "data_type": str(row["data_type"])} for row in columns]
    COLUMNS_FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    COLUMNS_FIXTURE.write_text(json.dumps(rows, indent=1) + "\n")
    names = {row["name"] for row in rows}
    missing = {k: v for k, v in archive._COLUMNS.items() if v not in names}
    assert not missing, f"archive._COLUMNS names not in roman_wfi: {missing}; see {COLUMNS_FIXTURE}"


def test_search(found: Table) -> None:
    dataset = archive._COLUMNS["dataset"]
    assert dataset in found.colnames, f"no {dataset!r} column; got {found.colnames}"
    for value in found[dataset]:
        parse_id(str(value))


def test_download_open_convert(found: Table, settings: Settings, tmp_path: Path) -> None:
    # one calibrated exposure, about 200 MB
    paths = archive.download(found[:1], settings=settings, progress=False)
    assert len(paths) == 1
    assert paths[0].is_file() and paths[0].name.endswith("_cal.asdf")
    image = open_image(paths[0])
    assert image.level == "L2"
    assert image.wcs is not None
    out = to_fits(paths[0], tmp_path / "live.fits")
    with fits.open(out) as hdul:
        assert hdul["SCI"].header["CTYPE1"].startswith("RA---")
        assert "WCSERRMX" in hdul["SCI"].header, "to_fits did not measure the SIP error"
        print(f"\n{paths[0].name}: WCSERRMX = {hdul['SCI'].header['WCSERRMX']} arcsec")
