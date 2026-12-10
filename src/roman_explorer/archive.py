"""Search and download the Roman WFI archive at MAST (FR-1 to FR-5).

:func:`search` wraps ``astroquery.mast.MastMissions(mission="roman_wfi")``:

* filters by target name, coordinates + radius, program, filter and level, combinable;
* retries transient failures (timeout, connection error, HTTP 5xx and 429) with
  exponential backoff, up to ``Settings.retries`` attempts and ``Settings.max_wait``
  seconds, then raises :class:`~roman_explorer.errors.MastUnavailable`;
* keeps only observations that started on or after ``since`` (filtered by MAST and
  checked again here), and adds their start time as ``obs_date``;
* with ``with_size=True``, adds the size in bytes of each row's science file
  (``size_bytes``), at the cost of one product-list request per dataset;
* serves an identical search made less than ``Settings.search_ttl`` ago (24 h) from an
  on-disk cache (``<cache>/searches/<sha256>.ecsv``), unless ``refresh=True``;
* authenticates with ``MAST_API_TOKEN`` read from the environment when the client is
  created. The token is never stored, logged, hashed into the cache key or written out.

:func:`download` fetches the ASDF products of a search or of dataset IDs into
``<cache>/files/<dataset_id>/`` (or ``dest``): a complete file (same size as MAST
reports) is skipped, a partial one is downloaded again, and a file only appears at its
destination once it is complete.
"""

from __future__ import annotations

import contextlib
import functools
import hashlib
import json
import logging
import math
import os
import re
import shutil
import socket
import tempfile
import warnings
from collections.abc import Callable, Iterator, Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal, TypeVar

import astropy.units as u
import numpy as np
import requests
from astropy.coordinates import Angle, SkyCoord
from astropy.table import MaskedColumn, Table
from astroquery import log as astroquery_log
from astroquery import query as astroquery_query
from astroquery.exceptions import (
    AuthenticationWarning,
    InvalidQueryError,
    LoginError,
    ResolverError,
)
from astroquery.exceptions import TimeoutError as AstroqueryTimeout
from astroquery.mast import MastMissions
from astroquery.mast import conf as mast_conf
from requests.adapters import HTTPAdapter
from tenacity import (
    RetryCallState,
    RetryError,
    Retrying,
    retry_if_exception,
    stop_after_attempt,
    stop_after_delay,
    wait_exponential,
)
from tenacity.wait import wait_base

from . import config
from .config import Settings
from .errors import (
    AuthRequired,
    InvalidDatasetId,
    MastQueryError,
    MastUnavailable,
    TruncatedSearchWarning,
    UnexpectedMastResponse,
)
from .ids import WFI_FILTERS, parse_id

__all__ = ["LEVELS", "OBS_DATE_COLUMN", "SIZE_COLUMN", "Since", "download", "search"]

logger = logging.getLogger(__name__)

Level = Literal["L1", "L2", "L3"]
LEVELS: tuple[Level, ...] = ("L1", "L2", "L3")
MISSION = "roman_wfi"
DEFAULT_LIMIT = 5000

#: Logical name -> roman_wfi column name, confirmed against MAST by the remote test on
#: 2026-12-09 (column list in ``tests/data/roman_wfi_columns.json``).
_COLUMNS: dict[str, str] = {
    "dataset": "fileSetName",
    "program": "program",
    "filter": "optical_element",  # values in upper case, e.g. F213
    "level": "productLevel",
    # filled for L1/L2 exposures and L3 mosaics (checked against MAST on 2026-12-10)
    "date": "exposure_start_time",
}
#: Value of the level column for each level: MAST stores digits (L3 rows read "3, 4"
#: and match "3"; "L2" matches nothing).
_LEVEL_VALUES: dict[str, str] = {"L1": "1", "L2": "2", "L3": "3"}
#: Columns every search result must have.
_REQUIRED = ("dataset",)
#: Columns of a ``get_product_list`` table used by :func:`download`.
_PRODUCT_COLUMNS: dict[str, str] = {
    "filename": "filename",
    "size": "size",  # bytes
    "uri": "uri",  # optional: astroquery falls back to the file name
    "suffix": "file_suffix",  # optional: otherwise read from the file name
}
#: Columns added to every search result: the observation start (ISO, UTC, to the second)
#: and, on request, the science file size in bytes (masked when MAST gives none).
OBS_DATE_COLUMN = "obs_date"
SIZE_COLUMN = "size_bytes"
#: A date or time for ``since``: a ``date``, a ``datetime`` (naive means UTC) or an ISO
#: string such as ``"2026-11-01"`` or ``"2026-11-01T12:00:00Z"``.
Since = date | datetime | str
#: The science product of each level. A dataset also lists previews, catalogs,
#: segmentation maps and the CRDS reference files used to calibrate it (hundreds of MB
#: each): only this one file is downloaded.
_LEVEL_SUFFIX: dict[str, str] = {"L1": "_uncal", "L2": "_cal", "L3": "_coadd"}
#: L3 skycell mosaic IDs, e.g. ``r01006_p_v01001001001001_082m68x57y29_f213``; exposure
#: IDs (L1/L2) are parsed by :func:`ids.parse_id`.
_SKYCELL_ID = re.compile(r"^r\d{5}_p_v\d{14}_[0-9a-z]+_(?P<filter>[0-9a-z]+)$")

#: Wait strategy between attempts; tests replace it with ``tenacity.wait_none()``.
_wait: wait_base = wait_exponential(multiplier=2, min=2, max=60)
#: Clock used for the search-cache age; tests replace it.
_now: Callable[[], datetime] = lambda: datetime.now(UTC)  # noqa: E731

_T = TypeVar("_T")


def search(
    *,
    target: str | None = None,
    ra: float | None = None,
    dec: float | None = None,
    radius: str = "3 arcmin",
    program: int | None = None,
    filter: str | None = None,
    level: Level = "L2",
    limit: int = DEFAULT_LIMIT,
    since: Since | None = None,
    with_size: bool = False,
    refresh: bool = False,
    settings: Settings | None = None,
) -> Table:
    """Search Roman WFI observations at MAST.

    Args:
        target: object name, resolved by MAST (e.g. ``"M31"``); not with ``ra``/``dec``.
        ra, dec: ICRS coordinates in degrees; both or neither.
        radius: search radius around ``target`` or ``ra``/``dec`` (an angle string; at
            most 30 arcmin).
        program: Roman program number (e.g. 1006).
        filter: WFI imaging filter, e.g. ``"F158"`` (case-insensitive).
        level: product level, ``"L1"``, ``"L2"`` or ``"L3"``.
        limit: maximum number of rows.
        since: only observations that started at or after this date/time (UTC).
        with_size: add ``size_bytes``, the size of each row's science file at
            ``level`` (one product-list request per dataset; masked when unknown).
        refresh: ignore the search cache and query MAST.
        settings: cache directory, timeout, retries; default :class:`Settings`.

    Returns:
        The MAST table, plus ``obs_date`` (observation start, ISO UTC) when MAST gives
        it and ``size_bytes`` with ``with_size``; ``meta["roman_explorer"]`` holds the
        query and when it was made.

    Raises:
        ValueError: invalid or inconsistent arguments.
        MastUnavailable: MAST did not answer after all attempts.
        AuthRequired: MAST refused access (HTTP 401/403) or the token in
            ``MAST_API_TOKEN`` (invalid or expired).
        MastQueryError: MAST rejected the query (HTTP 4xx, invalid criteria, unknown
            target name).
        UnexpectedMastResponse: the answer could not be read or lacks a required column.

    Warns:
        TruncatedSearchWarning: the table has ``limit`` rows, so MAST may have more.
    """
    settings = settings or Settings()
    params = _normalize(
        target=target,
        ra=ra,
        dec=dec,
        radius=radius,
        program=program,
        filter_=filter,
        level=level,
        limit=limit,
        since=since,
        with_size=with_size,
    )
    logger.debug("search parameters: %s", params)
    cache_file = settings.searches_dir / f"{_cache_key(params)}.ecsv"

    if not refresh:
        cached = _read_cache(cache_file, settings)
        if cached is not None:
            _warn_if_truncated(cached, params["limit"])
            return cached

    table = _with_retry(lambda: _query(params, settings), settings)
    _check_columns(table)
    table = _finish(table, _COLUMNS["date"], params.get("since"))
    if with_size:
        _add_sizes(
            table,
            _COLUMNS["dataset"],
            lambda: _client(settings),
            lambda client, name: _roman_size(client, name, params["level"], settings),
            settings,
        )
    table.meta["roman_explorer"] = {"query": params, "created_at": _now().isoformat()}
    _write_cache(cache_file, table)
    _warn_if_truncated(table, params["limit"])
    return table


def _warn_if_truncated(table: Table, limit: int) -> None:
    """MAST returns at most ``limit`` rows and does not say whether there were more."""
    if len(table) >= limit:
        warnings.warn(
            f"the search returned {_count(len(table), 'row')}, the limit: MAST may have more "
            "matching observations; raise the limit or narrow the search",
            TruncatedSearchWarning,
            stacklevel=3,
        )


def download(
    products: Table | str | Sequence[str],
    dest: Path | str | None = None,
    *,
    level: Level | None = None,
    settings: Settings | None = None,
    progress: bool = True,
) -> list[Path]:
    """Download the science file of each dataset of a search result or of dataset IDs.

    One file per dataset: the calibrated image ``_cal.asdf`` for L2, the mosaic
    ``_coadd.asdf`` for L3 and the raw ``_uncal.asdf`` for L1. The other products MAST
    lists for a dataset (previews, catalogs, segmentation maps, the reference files used
    to calibrate it) are not downloaded.

    Args:
        products: a table returned by :func:`search`, a dataset ID or a list of IDs.
        dest: directory for all files; default ``<cache>/files/<dataset_id>/``.
        level: product level to download. Default: the level column of a search table;
            for IDs, L3 for skycell mosaic IDs and L2 for exposure IDs.
        settings: cache directory, timeout, retries; default :class:`Settings`.
        progress: show astroquery's per-file progress bar.

    Returns:
        The local paths, in input order.

    Raises:
        InvalidDatasetId: an ID is malformed (checked before contacting MAST).
        ValueError: no dataset given, the table has no dataset column, or an unknown
            level.
        MastUnavailable: MAST did not answer after all attempts.
        AuthRequired: MAST refused access to a file or the token.
        MastQueryError: MAST has no product of that level for a dataset, or rejected a
            request.
        UnexpectedMastResponse: a product list could not be read, or a downloaded file
            does not have the size MAST reported.
    """
    settings = settings or Settings()
    if level is not None and level not in LEVELS:
        raise ValueError(f"level must be one of {', '.join(LEVELS)}, got {level!r}")
    datasets = _datasets(products, level)
    paths: list[Path] = []
    with _socket_timeout(settings.timeout):
        client = _with_retry(lambda: _client(settings), settings)
        for dataset, dataset_level in datasets:
            rows = _with_retry(
                functools.partial(_science_products, client, dataset, dataset_level), settings
            )
            target_dir = Path(dest) if dest is not None else settings.files_dir / dataset
            for row in rows:
                paths.append(_fetch(client, row, target_dir, settings, progress=progress))
    return paths


# --- MAST access -------------------------------------------------------------------------


def _client(settings: Settings, mission: str = MISSION) -> Any:
    """The MAST client for ``mission`` (default ``roman_wfi``), configured with
    ``settings.timeout``.

    astroquery reads ``conf.timeout`` only when the client is built (and accepts whole
    seconds only), and checks it after the response arrives. The client is therefore
    built inside ``set_temp``, and its session also gets a real socket timeout and a
    hook that raises HTTP 5xx as :class:`requests.HTTPError` before astroquery folds
    HTTP 500 into ``InvalidQueryError`` (so a 500 is retried like any other 5xx).
    """
    token = config.mast_token()
    with mast_conf.set_temp("timeout", math.ceil(settings.timeout)):
        if token is None:
            client = MastMissions(mission=mission)
        else:
            client = MastMissions(mission=mission, mast_token=token)
    session = getattr(client, "_session", None)
    if isinstance(session, requests.Session):
        adapter = _TimeoutAdapter(settings.timeout)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        session.hooks["response"].append(_raise_server_error)
    return client


class _TimeoutAdapter(HTTPAdapter):
    """Applies a default (connect, read) timeout to every request of a session."""

    def __init__(self, timeout: float) -> None:
        super().__init__()
        self._timeout = timeout

    def send(
        self,
        request: requests.PreparedRequest,
        stream: bool = False,
        timeout: float | tuple[float | None, float | None] | None = None,
        verify: bool | str = True,
        cert: str | tuple[str, str] | None = None,
        proxies: dict[str, str] | None = None,
    ) -> requests.Response:
        return super().send(
            request,
            stream=stream,
            timeout=self._timeout if timeout is None else timeout,
            verify=verify,
            cert=cert,
            proxies=proxies,
        )


def _raise_server_error(response: requests.Response, *args: Any, **kwargs: Any) -> None:
    if response.status_code >= 500:
        response.raise_for_status()


def _query(params: dict[str, Any], settings: Settings) -> Table:
    criteria: dict[str, Any] = {}
    if params["program"] is not None:
        criteria[_COLUMNS["program"]] = params["program"]
    if params["filter"] is not None:
        criteria[_COLUMNS["filter"]] = params["filter"]
    criteria[_COLUMNS["level"]] = _LEVEL_VALUES[params["level"]]
    if params.get("since") is not None:
        criteria[_COLUMNS["date"]] = f">={params['since']}"

    position: dict[str, Any] = {}
    if params["target"] is not None:
        position["object_names"] = params["target"]
    elif params["ra"] is not None:
        position["coordinates"] = SkyCoord(params["ra"] * u.deg, params["dec"] * u.deg)
    if position:
        position["radius"] = params["radius_arcsec"] * u.arcsec

    with _socket_timeout(settings.timeout):
        client = _client(settings)
        try:
            result = client.query_criteria(limit=params["limit"], **position, **criteria)
        except (json.JSONDecodeError, KeyError, TypeError, RuntimeError) as exc:
            # astroquery's reaction to a malformed answer (HTML instead of JSON, missing
            # fields); TypeError comes from its own re-raise of JSONDecodeError.
            raise UnexpectedMastResponse(
                f"MAST sent an answer that could not be read ({_describe(exc)})"
            ) from exc
    return Table(result)


@contextlib.contextmanager
def _socket_timeout(seconds: float) -> Iterator[None]:
    """Default timeout for sockets opened while querying MAST.

    astroquery sends some requests (token login, column list, name resolution) with a
    bare ``requests.get`` or before the client's session can be configured; those
    sockets take the process default. It is restored afterwards. The default is
    process-wide: a search running in one thread sets it for the others meanwhile.
    """
    previous = socket.getdefaulttimeout()
    socket.setdefaulttimeout(seconds)
    try:
        yield
    finally:
        socket.setdefaulttimeout(previous)


def _with_retry(call: Callable[[], _T], settings: Settings) -> _T:
    """Run ``call`` retrying transient MAST failures; map the final failure to our errors."""
    retrying = Retrying(
        stop=stop_after_attempt(settings.retries) | stop_after_delay(settings.max_wait),
        wait=_wait,
        retry=retry_if_exception(_is_transient),
        before_sleep=_log_retry(settings),
        reraise=False,
    )
    try:
        return retrying(call)
    except RetryError as exc:
        cause = exc.last_attempt.exception()
        raise MastUnavailable(
            f"MAST did not respond after {exc.last_attempt.attempt_number} attempts "
            f"({_describe(cause)}); try again in a few minutes"
        ) from cause
    except requests.HTTPError as exc:
        status = _status(exc)
        if status in (401, 403):
            raise AuthRequired(
                f"MAST refused access (HTTP {status}): set MAST_API_TOKEN "
                "(a MyST token, valid for 60 days)"
            ) from exc
        raise MastQueryError(f"MAST rejected the query ({_describe(exc)})") from exc
    except LoginError as exc:
        raise AuthRequired(
            "MAST refused the token in MAST_API_TOKEN (invalid or expired): create a new "
            "one at https://auth.mast.stsci.edu/token (valid for 60 days)"
        ) from exc
    except ResolverError as exc:
        raise MastQueryError(f"MAST could not resolve the target name: {exc}") from exc
    except InvalidQueryError as exc:
        raise MastQueryError(f"MAST rejected the query: {exc}") from exc


def _is_transient(exc: BaseException) -> bool:
    if isinstance(exc, requests.HTTPError):
        status = _status(exc)
        return status is not None and (status >= 500 or status == 429)
    return isinstance(
        exc,
        requests.Timeout
        | requests.ConnectionError
        # a stream cut mid-transfer (requests raises these, not ConnectionError)
        | requests.exceptions.ChunkedEncodingError
        | requests.exceptions.ContentDecodingError
        | AstroqueryTimeout
        | TimeoutError
        | ConnectionError,
    )


def _log_retry(settings: Settings) -> Callable[[RetryCallState], None]:
    def log(state: RetryCallState) -> None:
        sleep = state.next_action.sleep if state.next_action else 0.0
        error = state.outcome.exception() if state.outcome else None
        logger.warning(
            "MAST did not respond (%s), attempt %d/%d in %.0f s",
            _describe(error),
            state.attempt_number + 1,
            settings.retries,
            sleep,
        )

    return log


def _status(exc: requests.HTTPError) -> int | None:
    response = exc.response
    return None if response is None else int(response.status_code)


def _describe(exc: BaseException | None) -> str:
    if exc is None:
        return "unknown error"
    if isinstance(exc, requests.HTTPError) and _status(exc) is not None:
        return f"HTTP {_status(exc)}"
    detail = str(exc).splitlines()[0] if str(exc) else ""
    return f"{type(exc).__name__}: {detail}" if detail else type(exc).__name__


def _check_columns(table: Table) -> None:
    missing = [_COLUMNS[name] for name in _REQUIRED if _COLUMNS[name] not in table.colnames]
    if missing and len(table) > 0:
        raise UnexpectedMastResponse(
            f"the MAST result has no column {', '.join(missing)}; "
            f"available columns: {', '.join(table.colnames)}"
        )


# --- Download ----------------------------------------------------------------------------


def _datasets(products: Table | str | Sequence[str], level: str | None) -> list[tuple[str, str]]:
    """``(canonical dataset ID, level)`` pairs, in input order, without repeats."""
    levels: list[str | None]
    if isinstance(products, Table):
        column = _COLUMNS["dataset"]
        if column not in products.colnames:
            raise ValueError(
                f"the table has no {column!r} column: pass a table returned by search()"
            )
        raw = [str(value) for value in products[column]]
        searched = products.meta.get("roman_explorer", {}).get("query", {}).get("level")
        level_column = _COLUMNS["level"]
        if level is None and searched in LEVELS:
            levels = [searched] * len(raw)  # the level the table was searched with
        elif level is None and level_column in products.colnames:
            levels = [_level_from_column(value) for value in products[level_column]]
        else:
            levels = [level] * len(raw)
    else:
        raw = [products] if isinstance(products, str) else [str(value) for value in products]
        levels = [level] * len(raw)
    if not raw:
        raise ValueError("no dataset to download")
    pairs: list[tuple[str, str]] = []
    for text, given in zip(raw, levels, strict=True):
        dataset, kind = _canonical_id(text)
        pairs.append((dataset, given or ("L3" if kind == "skycell" else "L2")))
    return list(dict.fromkeys(pairs))


def _canonical_id(text: str) -> tuple[str, str]:
    """Validate a dataset ID: ``(canonical ID, "skycell" | "exposure")``."""
    candidate = text.strip().lower()
    match = _SKYCELL_ID.match(candidate)
    if match is not None:
        filter_ = match.group("filter")
        if filter_ not in WFI_FILTERS:
            raise InvalidDatasetId(
                text, "skycell filter", f"one of {', '.join(sorted(WFI_FILTERS))}", filter_
            )
        return candidate, "skycell"
    return str(parse_id(text)), "exposure"  # raises InvalidDatasetId with the reason


def _level_from_column(value: Any) -> str | None:
    """Level of a row from ``productLevel``, only when it names a single level.

    The column lists the levels available for the dataset (exposures read e.g. "1, 2",
    skycells "3, 4"), so a list says nothing about the level wanted: ``None`` then, and
    the default for the kind of ID applies.
    """
    levels = {f"L{ch}" for ch in str(value) if ch.isdigit()} & set(LEVELS)
    return levels.pop() if len(levels) == 1 and "," not in str(value) else None


def _science_products(client: Any, dataset: str, level: str) -> list[dict[str, Any]]:
    """The science file of one dataset at ``level`` (one row, as a plain dict)."""
    suffix = _LEVEL_SUFFIX[level]
    try:
        products = client.get_product_list(dataset)
    except (json.JSONDecodeError, KeyError, TypeError, RuntimeError) as exc:
        raise UnexpectedMastResponse(
            f"the MAST product list for {dataset} could not be read ({_describe(exc)})"
        ) from exc
    missing = MastQueryError(f"MAST has no {level} product ({suffix}.asdf) for dataset {dataset}")
    # No product: astroquery returns a table without columns.
    if len(products) == 0:
        raise missing
    if _PRODUCT_COLUMNS["filename"] not in products.colnames:
        raise UnexpectedMastResponse(
            f"the MAST product list has no column {_PRODUCT_COLUMNS['filename']}; "
            f"available columns: {', '.join(products.colnames)}"
        )
    rows: dict[str, dict[str, Any]] = {}
    for row in products:
        name = Path(str(row[_PRODUCT_COLUMNS["filename"]])).name
        if not name.endswith(".asdf") or _suffix(row, name) != suffix:
            continue
        # one row per file name (MAST may list a file twice)
        rows.setdefault(name, {column: row[column] for column in products.colnames})
    if not rows:
        raise missing
    return list(rows.values())


def _suffix(row: Any, name: str) -> str:
    """The product suffix (``_cal``...): MAST's ``file_suffix``, else from the name."""
    column = _PRODUCT_COLUMNS["suffix"]
    if column in row.colnames and str(row[column]).strip() not in ("", "--"):
        return str(row[column]).strip()
    stem = name.rsplit(".", 1)[0]
    return "_" + stem.rsplit("_", 1)[-1] if "_" in stem else ""


def _fetch(
    client: Any, row: dict[str, Any], target_dir: Path, settings: Settings, *, progress: bool
) -> Path:
    """Download one product to ``target_dir`` unless a complete copy is already there."""
    filename = Path(str(row[_PRODUCT_COLUMNS["filename"]])).name
    uri = str(row.get(_PRODUCT_COLUMNS["uri"]) or filename)
    size = _expected_size(row)
    target = target_dir / filename
    if size is not None and target.is_file() and target.stat().st_size == size:
        logger.info("%s already downloaded (%s), skipped", filename, _human(size))
        return target
    if size is None and target.is_file():
        logger.warning("MAST gives no size for %s: downloading it again", filename)
    label = f"downloading {filename}" + (f" ({_human(size)})" if size else "")
    if not progress:  # with the bar shown, the label is the bar's header instead
        logger.info("%s", label)
    target_dir.mkdir(parents=True, exist_ok=True)
    _remove_stale_workdirs(target_dir)
    _with_retry(
        lambda: _download_once(client, uri, target, size, progress=progress, label=label),
        settings,
    )
    return target


#: A ``.download-*`` directory older than this was left by a killed process.
_STALE_WORKDIR_SECONDS = 24 * 3600


def _remove_stale_workdirs(directory: Path) -> None:
    """Remove private download directories left behind by a killed process.

    Only old ones: a recent directory may belong to a download running in parallel.
    """
    now = _now().timestamp()
    for workdir in directory.glob(".download-*"):
        with contextlib.suppress(OSError):
            if now - workdir.stat().st_mtime > _STALE_WORKDIR_SECONDS:
                shutil.rmtree(workdir, ignore_errors=True)


@contextlib.contextmanager
def _astroquery_progress(show: bool, label: str | None = None) -> Iterator[None]:
    """Hide astroquery's progress bar by raising its log level (never lowering it), or
    show it with ``label`` as its header.

    ``download_file(verbose=False)`` would read the whole file into memory, so files are
    always streamed with ``verbose=True`` and the bar is hidden this way instead. The
    astroquery logger is process-wide: while a download runs with ``progress=False``,
    other astroquery INFO messages in the process are hidden too.

    astroquery heads its bar with ``Downloading URL <url> to <private .download-* path>``;
    when the bar is shown, ``astroquery.query.ProgressBarOrSpinner`` is replaced for the
    duration of the download (process-wide too) by one that prints ``label`` instead.
    """
    if show:
        with _progress_label(label):
            yield
        return
    if astroquery_log.getEffectiveLevel() > logging.INFO:
        yield
        return
    previous = astroquery_log.level
    astroquery_log.setLevel(logging.WARNING)
    try:
        yield
    finally:
        astroquery_log.setLevel(previous)


@contextlib.contextmanager
def _progress_label(label: str | None) -> Iterator[None]:
    """Give astroquery's progress bar the header ``label`` (no-op without one, or if
    astroquery no longer builds its bar through ``query.ProgressBarOrSpinner``)."""
    original = getattr(astroquery_query, "ProgressBarOrSpinner", None)
    if label is None or original is None:
        yield
        return

    class _Labeled(original):  # type: ignore[misc,valid-type]
        def __init__(self, total: Any, msg: str, *args: Any, **kwargs: Any) -> None:
            super().__init__(total, label, *args, **kwargs)

    astroquery_query.ProgressBarOrSpinner = _Labeled
    try:
        yield
    finally:
        astroquery_query.ProgressBarOrSpinner = original


def _download_once(
    client: Any,
    uri: str,
    target: Path,
    size: int | None,
    *,
    progress: bool,
    label: str | None = None,
) -> None:
    """One attempt: download into a private directory next to ``target``, then move."""
    workdir = Path(tempfile.mkdtemp(prefix=".download-", dir=target.parent))
    try:
        partial = workdir / target.name
        with warnings.catch_warnings(), _astroquery_progress(progress, label):
            # astroquery warns on HTTP 401 before returning an error status; the
            # status is turned into AuthRequired below, with our own guidance.
            warnings.simplefilter("ignore", AuthenticationWarning)
            status, message, _ = client.download_file(
                uri, local_path=partial, cache=False, verbose=True
            )
        if status == "ERROR":
            raise _download_error(str(message))
        got = partial.stat().st_size if partial.is_file() else None
        if got is None:
            raise ConnectionError(f"{target.name} was not downloaded")
        if size is not None and got != size:
            raise UnexpectedMastResponse(
                f"{target.name}: downloaded {got} bytes, MAST reports {size}; the file was not kept"
            )
        os.replace(partial, target)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


_HTTP_STATUS = re.compile(r"\b([1-5]\d\d) (?:Client|Server) Error\b")


def _download_error(message: str) -> Exception:
    """Rebuild the error astroquery's ``download_file`` turned into a status message."""
    match = _HTTP_STATUS.search(message)
    if match is None:
        return ConnectionError(message or "download failed")
    response = requests.Response()
    response.status_code = int(match.group(1))
    return requests.HTTPError(message, response=response)


def _expected_size(row: dict[str, Any]) -> int | None:
    value = row.get(_PRODUCT_COLUMNS["size"])
    try:
        size = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return size if size > 0 else None


def _count(n: int, noun: str) -> str:
    """``n`` and ``noun`` with a regular English plural: ``1 row``, ``2 rows``."""
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def _human(size: int) -> str:
    return f"{size / 1e6:.1f} MB" if size >= 1e5 else f"{size} B"


# --- Arguments ---------------------------------------------------------------------------


def _normalize(
    *,
    target: str | None,
    ra: float | None,
    dec: float | None,
    radius: str,
    program: int | None,
    filter_: str | None,
    level: str,
    limit: int,
    since: Since | None = None,
    with_size: bool = False,
) -> dict[str, Any]:
    """Validated, canonical parameters (also the cache key).

    ``since`` and ``with_size`` enter the key only when used, so the keys of searches
    without them are the same as before they existed.
    """
    if target is not None:
        target = " ".join(target.split())
        if not target:
            raise ValueError("target must not be empty")
    if (ra is None) != (dec is None):
        raise ValueError("give both ra and dec, or neither")
    if target is not None and ra is not None:
        raise ValueError("give a target name or ra/dec, not both")
    if ra is not None and dec is not None:
        if not 0 <= ra < 360:
            raise ValueError(f"ra must be in [0, 360) degrees, got {ra}")
        if not -90 <= dec <= 90:
            raise ValueError(f"dec must be in [-90, 90] degrees, got {dec}")
    try:
        radius_arcsec = float(Angle(radius).to_value(u.arcsec))
    except (ValueError, u.UnitsError, TypeError):
        raise ValueError(f"radius must be an angle such as '3 arcmin', got {radius!r}") from None
    if not 0 < radius_arcsec <= 30 * 60:
        raise ValueError(f"radius must be in (0, 30 arcmin], got {radius!r}")
    if program is not None and (isinstance(program, bool) or program <= 0):
        raise ValueError(f"program must be a positive integer, got {program!r}")
    if filter_ is not None:
        filter_ = filter_.strip().upper()
        if filter_.lower() not in WFI_FILTERS:
            choices = ", ".join(sorted(f.upper() for f in WFI_FILTERS))
            raise ValueError(f"unknown filter {filter_!r}; use one of {choices}")
    if level not in LEVELS:
        raise ValueError(f"level must be one of {', '.join(LEVELS)}, got {level!r}")
    if limit < 1:
        raise ValueError(f"limit must be at least 1, got {limit}")
    params: dict[str, Any] = {
        "mission": MISSION,
        "target": target,
        "ra": None if ra is None else round(float(ra), 7),
        "dec": None if dec is None else round(float(dec), 7),
        "radius_arcsec": round(radius_arcsec, 3),
        "program": None if program is None else int(program),
        "filter": filter_,
        "level": level,
        "limit": int(limit),
    }
    if since is not None:
        params["since"] = _since(since)
    if with_size:
        params["with_size"] = True
    return params


def _since(value: Since) -> str:
    """``value`` as an ISO UTC time to the second, e.g. ``2026-11-01T00:00:00``."""
    moment: datetime
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, date):
        moment = datetime(value.year, value.month, value.day)
    elif isinstance(value, str):
        text = value.strip()
        try:
            moment = datetime.fromisoformat(text)
        except ValueError:
            raise ValueError(
                f"since must be a date such as 2026-11-01 or 2026-11-01T12:00:00, got {value!r}"
            ) from None
    else:
        raise ValueError(f"since must be a date, a datetime or an ISO string, got {value!r}")
    if moment.tzinfo is not None:
        moment = moment.astimezone(UTC).replace(tzinfo=None)
    return moment.strftime("%Y-%m-%dT%H:%M:%S")


# --- Result columns ----------------------------------------------------------------------


def _iso(value: Any) -> str | None:
    """A MAST date value as ``YYYY-MM-DDTHH:MM:SS`` (``None`` when missing)."""
    if value is None or value is np.ma.masked:
        return None
    text = str(value).strip().replace(" ", "T")
    if not text or text == "--":
        return None
    return text[:19] if len(text) >= 10 else None


def _finish(table: Table, date_column: str | None, since: str | None) -> Table:
    """Keep the rows at or after ``since`` and add ``obs_date``, from ``date_column``.

    MAST applies ``since`` already; rows are checked again so the promise holds even if
    the archive ignored the condition. A row without a date is dropped when ``since`` is
    given (it cannot be shown to be recent). A result without the date column (MAST
    changed its default columns) is left as MAST filtered it, without ``obs_date``.
    """
    if date_column is None or date_column not in table.colnames:
        if since is not None and len(table) > 0:
            logger.debug("no %s column: since applied by MAST only", date_column)
        return table
    dates = [_iso(value) for value in table[date_column]]
    if since is not None:
        keep = [d is not None and d >= since for d in dates]
        if not all(keep):
            logger.debug("since: %d row(s) before %s dropped", keep.count(False), since)
            table = table[keep]
            dates = [d for d, k in zip(dates, keep, strict=True) if k]
    if OBS_DATE_COLUMN not in table.colnames:
        table[OBS_DATE_COLUMN] = MaskedColumn(
            [d or "" for d in dates], mask=[d is None for d in dates], dtype=str
        )
    return table


def _add_sizes(
    table: Table,
    dataset_column: str,
    make_client: Callable[[], Any],
    size_of: Callable[[Any, str], int | None],
    settings: Settings,
) -> None:
    """Add ``size_bytes``: ``size_of(client, dataset)`` once per distinct dataset.

    A dataset whose science file MAST does not list gets a masked size and a warning;
    MAST being unavailable or refusing access still fails the search.
    """
    names = [str(value) for value in table[dataset_column]] if len(table) else []
    sizes: dict[str, int | None] = {}
    if names:
        with _socket_timeout(settings.timeout):
            client = _with_retry(make_client, settings)
            for name in dict.fromkeys(names):
                try:
                    sizes[name] = size_of(client, name)
                except (MastQueryError, UnexpectedMastResponse, InvalidDatasetId) as exc:
                    logger.warning("no size for %s: %s", name, exc)
                    sizes[name] = None
    values = [sizes[name] for name in names]
    table[SIZE_COLUMN] = MaskedColumn(
        [v or 0 for v in values], mask=[v is None for v in values], dtype="int64"
    )


def _roman_size(client: Any, dataset: str, level: str, settings: Settings) -> int | None:
    """Size in bytes of the science file of a Roman dataset at ``level``."""
    canonical, _ = _canonical_id(dataset)
    rows = _with_retry(functools.partial(_science_products, client, canonical, level), settings)
    return _expected_size(rows[0])


# --- Search cache ------------------------------------------------------------------------


def _cache_key(params: dict[str, Any]) -> str:
    canonical = json.dumps(params, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _read_cache(path: Path, settings: Settings) -> Table | None:
    if not path.is_file():
        return None
    try:
        table = Table.read(path, format="ascii.ecsv")
        created = datetime.fromisoformat(table.meta["roman_explorer"]["created_at"])
        age = _now() - created
    except Exception as exc:  # corrupt or foreign file: ignore it and query again
        logger.debug("ignoring unreadable search cache %s: %s", path.name, exc)
        return None
    if not age < settings.search_ttl:
        return None
    logger.info("search served from cache (%.1f h old)", age.total_seconds() / 3600)
    return table


def _write_cache(path: Path, table: Table) -> None:
    partial = path.with_name(path.name + ".part")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        table.write(partial, format="ascii.ecsv", overwrite=True)
        os.replace(partial, path)
    except Exception as exc:  # a cache that cannot be written must not fail the search
        logger.warning("could not cache the search result: %s", exc)
    finally:
        with contextlib.suppress(OSError):
            partial.unlink(missing_ok=True)
