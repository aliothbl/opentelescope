"""The MAST provider: Roman, JWST and Hubble through ``astroquery.mast.MastMissions``.

Roman is served by :mod:`roman_explorer.archive`, unchanged. The other MAST missions
share its client, retry, timeout, error mapping, search cache and file download; only
the column names and the science file suffixes come from the :class:`Mission`.

A mission with ``caom_collection`` (Hubble) whose search returns no rows is searched
again in the MAST Observations catalog (CAOM), with the same criteria, and the rows are
renamed to the mission's columns; downloads still go through the mission product list.
"""

from __future__ import annotations

import functools
import json
import logging
import re
import warnings
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import astropy.units as u
from astropy.coordinates import SkyCoord
from astropy.table import Table
from astropy.time import Time
from astroquery.mast import Observations

from .. import archive
from ..config import Settings
from ..errors import (
    CatalogFallbackWarning,
    MastQueryError,
    TruncatedSearchWarning,
    UnexpectedMastResponse,
)
from .base import Mission

__all__ = ["MastProvider"]

logger = logging.getLogger("roman_explorer.archive")

_LEVELS = ("L1", "L2", "L3")


class MastProvider:
    """Search and download for the MAST missions."""

    name = "mast"

    def search(
        self,
        mission: Mission,
        *,
        target: str | None = None,
        ra: float | None = None,
        dec: float | None = None,
        radius: str = "3 arcmin",
        program: int | None = None,
        instrument: str | None = None,
        filter: str | None = None,
        level: str = "L2",
        limit: int = archive.DEFAULT_LIMIT,
        since: archive.Since | None = None,
        with_size: bool = False,
        refresh: bool = False,
        settings: Settings | None = None,
    ) -> Table:
        """Search ``mission`` at MAST with the common arguments.

        Same rules as :func:`roman_explorer.archive.search` (validation, retry, 24 h
        cache, truncation warning, ``since`` and ``obs_date``, ``with_size`` and
        ``size_bytes``); ``instrument`` is not used for Roman (WFI only).
        The result's ``meta["roman_explorer"]`` holds the query, including the mission.
        """
        if mission.name == "roman":
            if instrument is not None and instrument.strip().upper() != "WFI":
                raise ValueError("Roman searches cover the WFI only; leave out instrument")
            table = archive.search(
                target=target,
                ra=ra,
                dec=dec,
                radius=radius,
                program=program,
                filter=filter,
                level=level,  # type: ignore[arg-type]
                limit=limit,
                since=since,
                with_size=with_size,
                refresh=refresh,
                settings=settings,
            )
            table.meta["roman_explorer"]["mission"] = mission.name
            return table

        settings = settings or Settings()
        params = _normalize(
            mission,
            target=target,
            ra=ra,
            dec=dec,
            radius=radius,
            program=program,
            instrument=instrument,
            filter_=filter,
            level=level,
            limit=limit,
            since=since,
            with_size=with_size,
        )
        cache_file = settings.searches_dir / f"{archive._cache_key(params)}.ecsv"
        if not refresh:
            cached = archive._read_cache(cache_file, settings)
            if cached is not None:
                _warn_if_truncated(cached, limit)
                return cached
        table = archive._with_retry(lambda: _query(mission, params, settings), settings)
        source = "mission"
        if len(table) == 0 and mission.caom_collection is not None:
            table = archive._with_retry(lambda: _query_caom(mission, params, settings), settings)
            source = "caom"
            warnings.warn(
                f"the MAST {mission.title} search returned no rows; the results come from "
                "the MAST Observations catalog instead",
                CatalogFallbackWarning,
                stacklevel=3,
            )
        dataset = mission.columns["dataset"]
        if len(table) > 0 and dataset not in table.colnames:
            raise UnexpectedMastResponse(
                f"the MAST {mission.name} result has no column {dataset}; "
                f"available columns: {', '.join(table.colnames)}"
            )
        table = archive._finish(table, mission.columns.get("date"), params.get("since"))
        if with_size:
            assert mission.mast_name is not None
            mast_name = mission.mast_name
            archive._add_sizes(
                table,
                dataset,
                lambda: archive._client(settings, mast_name),
                lambda client, name: _size(client, mission, name, params["level"], settings),
                settings,
            )
        table.meta["roman_explorer"] = {
            "query": params,
            "mission": mission.name,
            "source": source,
            "created_at": archive._now().isoformat(),
        }
        archive._write_cache(cache_file, table)
        _warn_if_truncated(table, limit)
        return table

    def download(
        self,
        mission: Mission,
        products: Table | str | Sequence[str],
        dest: Path | str | None = None,
        *,
        level: str | None = None,
        settings: Settings | None = None,
        progress: bool = True,
    ) -> list[Path]:
        """Download the science file of each dataset (one file per dataset).

        ``level`` picks the file (JWST ``_uncal``/``_cal``/``_i2d``; HST
        ``_raw``/``_flc`` or ``_flt``/``_drc`` or ``_drz``); default: the level the
        table was searched with, else L2.
        """
        if mission.name == "roman":
            return archive.download(
                products,
                dest,
                level=level,  # type: ignore[arg-type]
                settings=settings,
                progress=progress,
            )
        settings = settings or Settings()
        if level is not None and level not in _LEVELS:
            raise ValueError(f"level must be one of {', '.join(_LEVELS)}, got {level!r}")
        datasets, searched = _datasets(mission, products)
        chosen = level or searched or "L2"
        paths: list[Path] = []
        with archive._socket_timeout(settings.timeout):
            assert mission.mast_name is not None
            client = archive._with_retry(
                lambda: archive._client(settings, mission.mast_name or ""), settings
            )
            for dataset in datasets:
                row = archive._with_retry(
                    functools.partial(_science_product, client, mission, dataset, chosen),
                    settings,
                )
                target_dir = Path(dest) if dest is not None else settings.files_dir / dataset
                paths.append(archive._fetch(client, row, target_dir, settings, progress=progress))
        return paths


# --- Search ------------------------------------------------------------------------------


def _normalize(
    mission: Mission,
    *,
    target: str | None,
    ra: float | None,
    dec: float | None,
    radius: str,
    program: int | None,
    instrument: str | None,
    filter_: str | None,
    level: str,
    limit: int,
    since: archive.Since | None = None,
    with_size: bool = False,
) -> dict[str, Any]:
    """Validated parameters (also the cache key, with the MAST mission name)."""
    if level not in _LEVELS:
        raise ValueError(f"level must be one of {', '.join(_LEVELS)}, got {level!r}")
    # Position, program and limit follow the Roman rules; the WFI filter check does not
    # apply, so the filter is validated here.
    base = archive._normalize(
        target=target,
        ra=ra,
        dec=dec,
        radius=radius,
        program=program,
        filter_=None,
        level=level,
        limit=limit,
        since=since,
        with_size=with_size,
    )
    if filter_ is not None:
        filter_ = filter_.strip().upper()
        if not filter_ or not filter_.replace("-", "").replace("_", "").isalnum():
            raise ValueError(f"filter must be a filter name such as F200W, got {filter_!r}")
    if instrument is not None:
        instrument = instrument.strip().upper()
        if not instrument or not instrument.replace("/", "").replace("-", "").isalnum():
            raise ValueError(f"instrument must be a name such as NIRCAM, got {instrument!r}")
    base.update(mission=mission.mast_name, filter=filter_, instrument=instrument)
    if since is not None and "date" not in mission.columns:
        raise ValueError(f"since is not supported for {mission.title} searches yet")
    return base


def _query(mission: Mission, params: dict[str, Any], settings: Settings) -> Table:
    columns = mission.columns
    criteria: dict[str, Any] = dict(mission.fixed_criteria)
    if params["program"] is not None:
        criteria[columns["program"]] = params["program"]
    if params["instrument"] is not None:
        criteria[columns["instrument"]] = f"*{params['instrument']}*"
    if params["filter"] is not None:
        value = params["filter"]
        criteria[columns["filter"]] = f"*{value}*" if mission.filter_wildcard else value
    level_value = mission.level_values.get(params["level"])
    if level_value is not None and "level" in columns:
        criteria[columns["level"]] = level_value
    if params.get("since") is not None and "date" in columns:
        criteria[columns["date"]] = f">={params['since']}"

    position: dict[str, Any] = {}
    if params["target"] is not None:
        position["object_names"] = params["target"]
    elif params["ra"] is not None:
        position["coordinates"] = SkyCoord(params["ra"] * u.deg, params["dec"] * u.deg)
    if position:
        position["radius"] = params["radius_arcsec"] * u.arcsec

    assert mission.mast_name is not None
    with archive._socket_timeout(settings.timeout):
        client = archive._client(settings, mission.mast_name)
        try:
            result = client.query_criteria(limit=params["limit"], **position, **criteria)
        except (json.JSONDecodeError, KeyError, TypeError, RuntimeError) as exc:
            raise UnexpectedMastResponse(
                f"MAST sent an answer that could not be read ({archive._describe(exc)})"
            ) from exc
    return Table(result)


#: CAOM rows fetched per wanted row: rows that are not datasets of the mission (HAP
#: products, spectra...) are dropped after the query.
_CAOM_OVERFETCH = 3
#: Upper end of the open-ended CAOM ``t_min`` range used by ``since`` (year 2132).
_MJD_MAX = 100000.0


def _query_caom(mission: Mission, params: dict[str, Any], settings: Settings) -> Table:
    """The search in the MAST Observations catalog (CAOM), with the mission's columns."""
    criteria: dict[str, Any] = {
        "obs_collection": mission.caom_collection,
        "dataproduct_type": "image",
        "intentType": "science",
    }
    if params["program"] is not None:
        criteria["proposal_id"] = str(params["program"])
    if params["instrument"] is not None:
        criteria["instrument_name"] = f"*{params['instrument']}*"
    if params["filter"] is not None:
        criteria["filters"] = f"*{params['filter']}*"
    if params["target"] is not None:
        criteria["objectname"] = params["target"]
    elif params["ra"] is not None:
        criteria["coordinates"] = SkyCoord(params["ra"] * u.deg, params["dec"] * u.deg)
    if "objectname" in criteria or "coordinates" in criteria:
        criteria["radius"] = params["radius_arcsec"] * u.arcsec
    if params.get("since") is not None:
        # t_min is an MJD, a continuous column: a [min, max] range
        criteria["t_min"] = [float(Time(params["since"], format="isot").mjd), _MJD_MAX]

    with archive._socket_timeout(settings.timeout):
        try:
            result = Observations.query_criteria(
                pagesize=params["limit"] * _CAOM_OVERFETCH, page=1, **criteria
            )
        except (json.JSONDecodeError, KeyError, TypeError, RuntimeError) as exc:
            raise UnexpectedMastResponse(
                f"the MAST Observations catalog sent an answer that could not be read "
                f"({archive._describe(exc)})"
            ) from exc
    return _caom_to_mission(mission, Table(result), params["limit"])


def _caom_to_mission(mission: Mission, caom: Table, limit: int) -> Table:
    """CAOM rows that are datasets of ``mission``, renamed to the mission's columns."""
    wanted = mission.caom_columns
    dataset_column = mission.columns["dataset"]
    source = wanted[dataset_column]
    if len(caom) > 0 and source not in caom.colnames:
        raise UnexpectedMastResponse(
            f"the MAST Observations result has no column {source}; "
            f"available columns: {', '.join(caom.colnames)}"
        )
    pattern = re.compile(mission.caom_dataset_pattern)
    rows = [row for row in caom if pattern.fullmatch(str(row[source]))][:limit]
    columns: dict[str, list[Any]] = {}
    for column, caom_column in wanted.items():
        if caom_column not in caom.colnames:
            continue
        columns[column] = [_caom_value(caom_column, row[caom_column]) for row in rows]
    if not rows:
        return Table(names=list(columns), dtype=[str] * len(columns))
    return Table(columns)


def _caom_value(column: str, value: Any) -> Any:
    """A CAOM value in the form a mission search gives it."""
    if column == "obs_id":
        return str(value).upper()
    if column == "proposal_id":
        text = str(value).strip()
        return int(text) if text.isdigit() else -1
    if column in ("t_min", "t_max"):
        try:
            return str(Time(float(value), format="mjd").isot)
        except (TypeError, ValueError):
            return ""
    return value.item() if hasattr(value, "item") else value


def _warn_if_truncated(table: Table, limit: int) -> None:
    if len(table) >= limit:
        warnings.warn(
            f"the search returned {archive._count(len(table), 'row')}, the limit: MAST may "
            "have more matching observations; raise the limit or narrow the search",
            TruncatedSearchWarning,
            stacklevel=4,
        )


def _size(
    client: Any, mission: Mission, dataset: str, level: str, settings: Settings
) -> int | None:
    """Size in bytes of the science file of ``dataset`` at ``level``."""
    entry = archive._with_retry(
        functools.partial(_science_product, client, mission, dataset, level), settings
    )
    return archive._expected_size(entry)


# --- Download ----------------------------------------------------------------------------


def _datasets(
    mission: Mission, products: Table | str | Sequence[str]
) -> tuple[list[str], str | None]:
    """Dataset names in input order without repeats, and the level of a search table."""
    searched: str | None = None
    if isinstance(products, Table):
        column = mission.columns["dataset"]
        if column not in products.colnames:
            raise ValueError(
                f"the table has no {column!r} column: pass a {mission.name} table "
                "returned by search()"
            )
        raw = [str(value) for value in products[column]]
        info = products.meta.get("roman_explorer", {})
        table_mission = info.get("mission")
        if table_mission not in (None, mission.name):
            raise ValueError(f"the table comes from a {table_mission} search, not {mission.name}")
        level = info.get("query", {}).get("level")
        searched = level if level in _LEVELS else None
    else:
        raw = [products] if isinstance(products, str) else [str(value) for value in products]
    names = [text.strip() for text in raw]
    if not names:
        raise ValueError("no dataset to download")
    for text in names:
        if not text or "/" in text or any(ch.isspace() for ch in text):
            raise ValueError(f"invalid {mission.name} dataset name {text!r}")
    return list(dict.fromkeys(names)), searched


def _file_suffix(name: str) -> str:
    stem = name.split(".", 1)[0]
    return "_" + stem.rsplit("_", 1)[-1].lower() if "_" in stem else ""


def _science_product(client: Any, mission: Mission, dataset: str, level: str) -> dict[str, Any]:
    """The preferred science file of ``dataset`` at ``level``, as a plain dict."""
    suffixes = mission.level_suffixes[level]
    try:
        products = client.get_product_list(dataset)
    except (json.JSONDecodeError, KeyError, TypeError, RuntimeError) as exc:
        raise UnexpectedMastResponse(
            f"the MAST product list for {dataset} could not be read ({archive._describe(exc)})"
        ) from exc
    wanted = " or ".join(f"{s}.fits" for s in suffixes)
    missing = MastQueryError(f"MAST has no {level} product ({wanted}) for dataset {dataset}")
    if len(products) == 0:
        raise missing
    if "filename" not in products.colnames:
        raise UnexpectedMastResponse(
            "the MAST product list has no column filename; "
            f"available columns: {', '.join(products.colnames)}"
        )
    by_suffix: dict[str, dict[str, Any]] = {}
    for row in products:
        name = Path(str(row["filename"])).name
        if not name.lower().endswith(".fits"):
            continue
        suffix = _file_suffix(name)
        if suffix in suffixes:
            entry = {column: row[column] for column in products.colnames}
            entry["filename"] = name
            uri = str(entry.get("uri") or "").strip()
            if not uri or uri == "--":
                entry["uri"] = f"{dataset}/{name}"
            by_suffix.setdefault(suffix, entry)
    for suffix in suffixes:
        if suffix in by_suffix:
            return by_suffix[suffix]
    raise missing
