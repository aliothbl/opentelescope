"""Search the Roman WFI archive at MAST (FR-1, FR-3, FR-4, FR-5).

:func:`search` wraps ``astroquery.mast.MastMissions(mission="roman_wfi")``:

* filters by target name, coordinates + radius, program, filter and level, combinable;
* retries transient failures (timeout, connection error, HTTP 5xx and 429) with
  exponential backoff, up to ``Settings.retries`` attempts and ``Settings.max_wait``
  seconds, then raises :class:`~roman_explorer.errors.MastUnavailable`;
* serves an identical search made less than ``Settings.search_ttl`` ago (24 h) from an
  on-disk cache (``<cache>/searches/<sha256>.ecsv``), unless ``refresh=True``;
* authenticates with ``MAST_API_TOKEN`` read from the environment when the client is
  created. The token is never stored, logged, hashed into the cache key or written out.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import math
import os
import socket
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypeVar

import astropy.units as u
import requests
from astropy.coordinates import Angle, SkyCoord
from astropy.table import Table
from astroquery.exceptions import InvalidQueryError, LoginError, ResolverError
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
from .errors import AuthRequired, MastQueryError, MastUnavailable, UnexpectedMastResponse
from .ids import WFI_FILTERS

__all__ = ["LEVELS", "search"]

logger = logging.getLogger(__name__)

Level = Literal["L1", "L2", "L3"]
LEVELS: tuple[Level, ...] = ("L1", "L2", "L3")
MISSION = "roman_wfi"
DEFAULT_LIMIT = 5000

#: Logical name -> roman_wfi column name. The Roman MAST columns are not documented yet:
#: these values are provisional and are validated in the remote test (task 9.0).
_COLUMNS: dict[str, str] = {
    "dataset": "fileSetName",  # validate in the remote test (task 9.0)
    "program": "program",  # validate in the remote test (task 9.0)
    "filter": "opt_elem",  # validate in the remote test (task 9.0)
    "level": "product_level",  # validate in the remote test (task 9.0)
}
#: Columns every search result must have.
_REQUIRED = ("dataset",)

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
    refresh: bool = False,
    settings: Settings | None = None,
) -> Table:
    """Search Roman WFI observations at MAST.

    Args:
        target: object name, resolved by MAST (e.g. ``"M31"``); not with ``ra``/``dec``.
        ra, dec: ICRS coordinates in degrees; both or neither.
        radius: search radius around ``target`` or ``ra``/``dec`` (an angle string; at
            most 30 arcmin).
        program: Roman program number (e.g. 1004).
        filter: WFI imaging filter, e.g. ``"F158"`` (case-insensitive).
        level: product level, ``"L1"``, ``"L2"`` or ``"L3"``.
        limit: maximum number of rows.
        refresh: ignore the search cache and query MAST.
        settings: cache directory, timeout, retries; default :class:`Settings`.

    Returns:
        The MAST table; ``meta["roman_explorer"]`` holds the query and when it was made.

    Raises:
        ValueError: invalid or inconsistent arguments.
        MastUnavailable: MAST did not answer after all attempts.
        AuthRequired: MAST refused access (HTTP 401/403) or the token in
            ``MAST_API_TOKEN`` (invalid or expired).
        MastQueryError: MAST rejected the query (HTTP 4xx, invalid criteria, unknown
            target name).
        UnexpectedMastResponse: the answer could not be read or lacks a required column.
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
    )
    logger.debug("search parameters: %s", params)
    cache_file = settings.searches_dir / f"{_cache_key(params)}.ecsv"

    if not refresh:
        cached = _read_cache(cache_file, settings)
        if cached is not None:
            return cached

    table = _with_retry(lambda: _query(params, settings), settings)
    _check_columns(table)
    table.meta["roman_explorer"] = {"query": params, "created_at": _now().isoformat()}
    _write_cache(cache_file, table)
    return table


# --- MAST access -------------------------------------------------------------------------


def _client(settings: Settings) -> Any:
    """The MAST client, configured with ``settings.timeout``.

    astroquery reads ``conf.timeout`` only when the client is built (and accepts whole
    seconds only), and checks it after the response arrives. The client is therefore
    built inside ``set_temp``, and its session also gets a real socket timeout and a
    hook that raises HTTP 5xx as :class:`requests.HTTPError` before astroquery folds
    HTTP 500 into ``InvalidQueryError`` (so a 500 is retried like any other 5xx).
    """
    token = config.mast_token()
    with mast_conf.set_temp("timeout", math.ceil(settings.timeout)):
        if token is None:
            client = MastMissions(mission=MISSION)
        else:
            client = MastMissions(mission=MISSION, mast_token=token)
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
    criteria[_COLUMNS["level"]] = params["level"]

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
) -> dict[str, Any]:
    """Validated, canonical parameters (also the cache key)."""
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
    return {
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
