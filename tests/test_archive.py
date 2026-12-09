from __future__ import annotations

import logging
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import astropy.units as u
import pytest
import requests
from astropy.coordinates import SkyCoord
from astropy.table import Table
from astroquery.exceptions import InvalidQueryError, LoginError, ResolverError
from astroquery.exceptions import TimeoutError as AstroqueryTimeout
from astroquery.mast import MastMissions
from tenacity import wait_none

from roman_explorer import archive
from roman_explorer.config import Settings
from roman_explorer.errors import (
    AuthRequired,
    MastQueryError,
    MastUnavailable,
    RomanExplorerError,
    UnexpectedMastResponse,
)

from .fakes import FakeMast, default_table, http_error

FAKE_TOKEN = "tok-MUST-NOT-LEAK-6789"
COLS = archive._COLUMNS


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2027, 3, 1, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    c = Clock()
    monkeypatch.setattr(archive, "_now", c)
    return c


@pytest.fixture(autouse=True)
def fake_mast(monkeypatch: pytest.MonkeyPatch, clock: Clock) -> Iterator[type[FakeMast]]:
    FakeMast.reset()
    monkeypatch.setattr(archive, "MastMissions", FakeMast)
    monkeypatch.setattr(archive, "_wait", wait_none())
    yield FakeMast


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(cache_dir=tmp_path / "cache", retries=5, max_wait=600)


def _query() -> dict[str, Any]:
    (query,) = FakeMast.queries
    return query


class TestFilters:
    def test_program_filter_level(self, settings: Settings) -> None:
        table = archive.search(program=1004, filter="f158", level="L2", settings=settings)
        assert len(table) == 2
        query = _query()
        assert query[COLS["program"]] == 1004
        assert query[COLS["filter"]] == "F158"
        assert query[COLS["level"]] == "L2"
        assert "coordinates" not in query and "object_names" not in query
        assert FakeMast.instances[0].mission == "roman_wfi"

    def test_target_and_radius(self, settings: Settings) -> None:
        archive.search(target="  M31 ", radius="5 arcmin", settings=settings)
        query = _query()
        assert query["object_names"] == "M31"
        assert query["radius"].to_value(u.arcmin) == pytest.approx(5)

    def test_coordinates(self, settings: Settings) -> None:
        archive.search(ra=10.5, dec=-20.25, radius="30 arcsec", level="L3", settings=settings)
        query = _query()
        coord = query["coordinates"]
        assert isinstance(coord, SkyCoord)
        assert (coord.ra.deg, coord.dec.deg) == pytest.approx((10.5, -20.25))
        assert query["radius"].to_value(u.arcsec) == pytest.approx(30)
        assert query[COLS["level"]] == "L3"

    def test_limit(self, settings: Settings) -> None:
        archive.search(program=1, limit=7, settings=settings)
        assert _query()["limit"] == 7

    def test_result_metadata(self, settings: Settings, clock: Clock) -> None:
        table = archive.search(program=1004, settings=settings)
        meta = table.meta["roman_explorer"]
        assert meta["query"]["program"] == 1004
        assert meta["created_at"] == clock.now.isoformat()


class TestValidation:
    @pytest.mark.parametrize(
        ("kwargs", "match"),
        [
            ({"ra": 10.0}, "both ra and dec"),
            ({"dec": 10.0}, "both ra and dec"),
            ({"target": "M31", "ra": 1.0, "dec": 2.0}, "not both"),
            ({"target": "   "}, "empty"),
            ({"ra": 360.0, "dec": 0.0}, "ra must be"),
            ({"ra": 1.0, "dec": 91.0}, "dec must be"),
            ({"target": "M31", "radius": "lots"}, "radius must be an angle"),
            ({"target": "M31", "radius": "31 arcmin"}, "30 arcmin"),
            ({"target": "M31", "radius": "0 arcsec"}, "30 arcmin"),
            ({"program": 0}, "positive integer"),
            ({"filter": "F999"}, "unknown filter 'F999'; use one of F062"),
            ({"level": "L4"}, "level must be one of L1, L2, L3"),
            ({"limit": 0}, "limit"),
        ],
    )
    def test_invalid_arguments(
        self, settings: Settings, kwargs: dict[str, Any], match: str
    ) -> None:
        with pytest.raises(ValueError, match=match):
            archive.search(settings=settings, **kwargs)
        assert FakeMast.queries == []


class TestCache:
    def test_second_identical_search_uses_cache(self, settings: Settings) -> None:
        first = archive.search(program=1004, filter="F158", settings=settings)
        second = archive.search(program=1004, filter="f158 ", settings=settings)
        assert len(FakeMast.queries) == 1
        assert list(second[COLS["dataset"]]) == list(first[COLS["dataset"]])
        assert len(list(settings.searches_dir.glob("*.ecsv"))) == 1

    def test_different_search_is_not_cached(self, settings: Settings) -> None:
        archive.search(program=1004, settings=settings)
        archive.search(program=1005, settings=settings)
        assert len(FakeMast.queries) == 2

    def test_expires_after_ttl(self, settings: Settings, clock: Clock) -> None:
        archive.search(program=1004, settings=settings)
        clock.now += timedelta(hours=23, minutes=59)
        archive.search(program=1004, settings=settings)
        assert len(FakeMast.queries) == 1
        clock.now += timedelta(hours=1, minutes=2)  # 25 h after the first query
        archive.search(program=1004, settings=settings)
        assert len(FakeMast.queries) == 2

    def test_refresh_queries_again(self, settings: Settings) -> None:
        archive.search(program=1004, settings=settings)
        archive.search(program=1004, refresh=True, settings=settings)
        assert len(FakeMast.queries) == 2

    def test_cache_hit_is_logged(
        self, settings: Settings, caplog: pytest.LogCaptureFixture
    ) -> None:
        archive.search(program=1004, settings=settings)
        with caplog.at_level(logging.INFO, logger="roman_explorer.archive"):
            archive.search(program=1004, settings=settings)
        assert "served from cache" in caplog.text

    def test_corrupt_cache_file_is_ignored(self, settings: Settings) -> None:
        archive.search(program=1004, settings=settings)
        (cache_file,) = settings.searches_dir.glob("*.ecsv")
        cache_file.write_text("not an ecsv file")
        table = archive.search(program=1004, settings=settings)
        assert len(table) == 2 and len(FakeMast.queries) == 2

    def test_unwritable_cache_does_not_fail(
        self, settings: Settings, caplog: pytest.LogCaptureFixture
    ) -> None:
        settings.cache_dir.mkdir(parents=True)
        settings.searches_dir.write_text("a file where the directory should be")
        with caplog.at_level(logging.WARNING, logger="roman_explorer.archive"):
            assert len(archive.search(program=1004, settings=settings)) == 2
        assert "could not cache" in caplog.text

    def test_settings_ttl(self, tmp_path: Path, clock: Clock) -> None:
        short = Settings(cache_dir=tmp_path / "c", search_ttl=timedelta(minutes=10))
        archive.search(program=1004, settings=short)
        clock.now += timedelta(minutes=11)
        archive.search(program=1004, settings=short)
        assert len(FakeMast.queries) == 2


class TestRetry:
    def test_timeout_then_success(
        self, settings: Settings, caplog: pytest.LogCaptureFixture
    ) -> None:
        FakeMast.reset([requests.Timeout("slow"), requests.ConnectionError("reset")])
        with caplog.at_level(logging.WARNING, logger="roman_explorer.archive"):
            table = archive.search(program=1004, settings=settings)
        assert len(table) == 2
        assert len(FakeMast.queries) == 3
        assert "MAST did not respond (Timeout: slow), attempt 2/5" in caplog.text
        assert "MAST did not respond (ConnectionError: reset), attempt 3/5" in caplog.text

    @pytest.mark.parametrize("status", [500, 502, 503, 429])
    def test_transient_http_statuses_are_retried(self, settings: Settings, status: int) -> None:
        FakeMast.reset([http_error(status)])
        archive.search(program=1004, settings=settings)
        assert len(FakeMast.queries) == 2

    def test_exhausted(self, settings: Settings) -> None:
        FakeMast.reset([requests.Timeout("slow")] * 5)
        with pytest.raises(
            MastUnavailable, match="after 5 attempts \\(Timeout: slow\\)"
        ) as excinfo:
            archive.search(program=1004, settings=settings)
        assert len(FakeMast.queries) == 5
        assert "try again in a few minutes" in str(excinfo.value)
        assert isinstance(excinfo.value, RomanExplorerError)

    def test_retries_setting(self, tmp_path: Path) -> None:
        FakeMast.reset([http_error(503)] * 2)
        with pytest.raises(MastUnavailable, match="after 2 attempts \\(HTTP 503\\)"):
            archive.search(program=1004, settings=Settings(cache_dir=tmp_path, retries=2))
        assert len(FakeMast.queries) == 2

    def test_time_limit(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        from tenacity import wait_fixed

        monkeypatch.setattr(archive, "_wait", wait_fixed(0.05))
        FakeMast.reset([requests.Timeout("slow")] * 5)
        with pytest.raises(MastUnavailable):
            archive.search(program=1, settings=Settings(cache_dir=tmp_path, max_wait=0.01))
        assert len(FakeMast.queries) < 5

    def test_404_is_not_retried(self, settings: Settings) -> None:
        FakeMast.reset([http_error(404)])
        with pytest.raises(MastQueryError, match="HTTP 404"):
            archive.search(program=1004, settings=settings)
        assert len(FakeMast.queries) == 1

    @pytest.mark.parametrize("status", [401, 403])
    def test_auth_errors(self, settings: Settings, status: int) -> None:
        FakeMast.reset([http_error(status)])
        with pytest.raises(AuthRequired, match="set MAST_API_TOKEN"):
            archive.search(program=1004, settings=settings)
        assert len(FakeMast.queries) == 1

    def test_unexpected_exception_propagates(self, settings: Settings) -> None:
        FakeMast.reset([ZeroDivisionError("bug")])
        with pytest.raises(ZeroDivisionError):
            archive.search(program=1004, settings=settings)
        assert len(FakeMast.queries) == 1

    def test_failures_are_not_cached(self, settings: Settings) -> None:
        FakeMast.reset([http_error(404)])
        with pytest.raises(MastQueryError):
            archive.search(program=1004, settings=settings)
        assert not settings.searches_dir.exists() or not any(settings.searches_dir.iterdir())


class TestColumns:
    def test_missing_dataset_column_lists_available(self, settings: Settings) -> None:
        FakeMast.reset([Table({"foo": [1], "bar": [2]})])
        with pytest.raises(UnexpectedMastResponse, match="available columns: foo, bar"):
            archive.search(program=1004, settings=settings)

    def test_empty_result_is_fine(self, settings: Settings) -> None:
        FakeMast.reset([Table({"foo": []})])
        assert len(archive.search(program=1004, settings=settings)) == 0


class TestToken:
    def test_token_reaches_the_client(
        self, settings: Settings, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("MAST_API_TOKEN", FAKE_TOKEN)
        archive.search(program=1004, settings=settings)
        assert FakeMast.instances[0].mast_token == FAKE_TOKEN

    def test_no_token(self, settings: Settings) -> None:
        archive.search(program=1004, settings=settings)
        assert FakeMast.instances[0].mast_token is None

    def test_token_never_logged_or_cached(
        self,
        settings: Settings,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        monkeypatch.setenv("MAST_API_TOKEN", FAKE_TOKEN)
        FakeMast.reset([requests.Timeout("slow"), default_table()])
        with caplog.at_level(logging.DEBUG, logger="roman_explorer"):
            archive.search(program=1004, settings=settings)
            archive.search(program=1004, settings=settings)  # cache hit
            FakeMast.reset([http_error(401)])
            with pytest.raises(AuthRequired) as excinfo:
                archive.search(program=1005, settings=settings)
        assert FAKE_TOKEN not in caplog.text
        assert FAKE_TOKEN not in str(excinfo.value)
        for path in settings.cache_dir.rglob("*"):
            if path.is_file():
                assert FAKE_TOKEN not in path.read_text(errors="replace")

    def test_cache_key_does_not_depend_on_token(
        self, settings: Settings, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        archive.search(program=1004, settings=settings)
        monkeypatch.setenv("MAST_API_TOKEN", FAKE_TOKEN)
        archive.search(program=1004, settings=settings)
        assert len(FakeMast.queries) == 1


class TestAstroqueryErrors:
    """astroquery raises its own exceptions; each maps to a package error."""

    def test_astroquery_timeout_is_retried(self, settings: Settings) -> None:
        FakeMast.reset([AstroqueryTimeout("Timeout limit of 42 exceeded.")])
        assert len(archive.search(program=1004, settings=settings)) == 2
        assert len(FakeMast.queries) == 2

    def test_astroquery_timeout_exhausted(self, settings: Settings) -> None:
        FakeMast.reset([AstroqueryTimeout("Timeout limit of 42 exceeded.")] * 5)
        with pytest.raises(MastUnavailable, match="TimeoutError: Timeout limit of 42"):
            archive.search(program=1004, settings=settings)

    def test_invalid_query(self, settings: Settings) -> None:
        FakeMast.reset([InvalidQueryError("Column 'opt_elem' not found in product table.")])
        with pytest.raises(MastQueryError, match="Column 'opt_elem' not found"):
            archive.search(program=1004, settings=settings)
        assert len(FakeMast.queries) == 1

    def test_unknown_target(self, settings: Settings) -> None:
        FakeMast.reset([ResolverError("Could not resolve Nowhere to a sky position.")])
        with pytest.raises(MastQueryError, match="could not resolve the target name"):
            archive.search(target="Nowhere", settings=settings)
        assert len(FakeMast.queries) == 1

    def test_rejected_token(self, settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("MAST_API_TOKEN", FAKE_TOKEN)
        FakeMast.reset()
        FakeMast.init_error = LoginError("MAST API token invalid!")
        with pytest.raises(AuthRequired, match="invalid or expired") as excinfo:
            archive.search(program=1004, settings=settings)
        assert FAKE_TOKEN not in str(excinfo.value)
        assert not FakeMast.queries


class TestRealClient:
    """``_client`` on the real astroquery class (no request is made when building it)."""

    @pytest.fixture
    def client(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Any:
        monkeypatch.setattr(archive, "MastMissions", MastMissions)
        return archive._client(Settings(cache_dir=tmp_path, timeout=41.2))

    def test_timeout_is_read_when_built(self, client: Any) -> None:
        from astroquery.mast import conf

        assert client._service_api_connection.TIMEOUT == 42  # whole seconds, rounded up
        assert conf.timeout == 600  # the global config is restored

    def test_session_has_a_socket_timeout(self, client: Any) -> None:
        adapter = client._session.get_adapter("https://mast.stsci.edu/search/")
        assert isinstance(adapter, archive._TimeoutAdapter)
        assert adapter._timeout == 41.2

    @pytest.mark.parametrize("status", [500, 503])
    def test_server_errors_raise_http_error(self, client: Any, status: int) -> None:
        response = requests.Response()
        response.status_code = status
        response.url = "https://mast.stsci.edu/search/roman_wfi"
        hooks = client._session.hooks["response"]
        assert archive._raise_server_error in hooks
        with pytest.raises(requests.HTTPError) as excinfo:
            archive._raise_server_error(response)
        assert archive._is_transient(excinfo.value)

    def test_client_errors_pass_through_the_hook(self, client: Any) -> None:
        response = requests.Response()
        response.status_code = 400
        archive._raise_server_error(response)  # left to astroquery (InvalidQueryError)


def test_fake_client_built_with_the_timeout(settings: Settings) -> None:
    from astroquery.mast import conf

    before = conf.timeout
    archive.search(program=1, settings=Settings(cache_dir=settings.cache_dir, timeout=41.2))
    assert FakeMast.instances[0].timeout == 42
    assert conf.timeout == before


def test_naive_cache_timestamp_is_ignored(settings: Settings) -> None:
    archive.search(program=1004, settings=settings)
    (path,) = settings.searches_dir.glob("*.ecsv")
    table = Table.read(path, format="ascii.ecsv")
    table.meta["roman_explorer"]["created_at"] = "2027-03-01T11:00:00"  # no timezone
    table.write(path, format="ascii.ecsv", overwrite=True)
    archive.search(program=1004, settings=settings)
    assert len(FakeMast.queries) == 2


def test_timeout_adapter_fills_in_the_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    def fake_send(self: Any, request: Any, **kwargs: Any) -> requests.Response:
        seen.update(kwargs)
        return requests.Response()

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", fake_send)
    adapter = archive._TimeoutAdapter(7.5)
    adapter.send(requests.PreparedRequest())
    assert seen["timeout"] == 7.5
    adapter.send(requests.PreparedRequest(), timeout=3)
    assert seen["timeout"] == 3


@pytest.mark.parametrize(
    "error",
    [
        TypeError("JSONDecodeError.__init__() missing 2 required positional arguments"),
        KeyError("column_name"),
        RuntimeError("An unexpected error occurred while attempting to get column list"),
        requests.JSONDecodeError("Expecting value", "<html>", 0),
    ],
)
def test_malformed_answers(settings: Settings, error: BaseException) -> None:
    FakeMast.reset([error])
    with pytest.raises(UnexpectedMastResponse, match="could not be read"):
        archive.search(program=1004, settings=settings)
    assert len(FakeMast.queries) == 1


def test_socket_timeout_during_the_exchange(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    import socket

    seen: list[float | None] = []
    original = FakeMast.query_criteria

    def spy(self: FakeMast, **kwargs: Any) -> Table:
        seen.append(socket.getdefaulttimeout())
        return original(self, **kwargs)

    monkeypatch.setattr(FakeMast, "query_criteria", spy)
    before = socket.getdefaulttimeout()
    archive.search(program=1, settings=Settings(cache_dir=settings.cache_dir, timeout=41.2))
    assert seen == [41.2]
    assert socket.getdefaulttimeout() == before


class TestRealClientTransport:
    """The real astroquery client end to end, with the HTTP transport stubbed (M-5)."""

    @pytest.fixture
    def transport(self, monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
        import json
        import socket

        calls: list[dict[str, Any]] = []
        status = {"POST": 500}

        def send(adapter: Any, request: requests.PreparedRequest, **kwargs: Any) -> Any:
            calls.append(
                {
                    "method": request.method,
                    "url": request.url,
                    "timeout": kwargs.get("timeout"),
                    "socket_default": socket.getdefaulttimeout(),
                }
            )
            response = requests.Response()
            response.request = request
            response.url = request.url or ""
            if request.method == "GET":  # column list
                columns = [
                    {"column_name": name, "qual_type": "string", "description": ""}
                    for name in COLS.values()
                ]
                response.status_code = 200
                response._content = json.dumps(columns).encode()
            else:
                response.status_code = status["POST"]
                response._content = b"server error"
            return response

        monkeypatch.setattr(archive, "MastMissions", MastMissions)
        monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
        calls.append({"status": status})  # handle for the tests; removed below
        return calls

    def _posts(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [c for c in calls if c.get("method") == "POST"]

    def test_http_500_is_retried(self, transport: list[dict[str, Any]], tmp_path: Path) -> None:
        settings = Settings(cache_dir=tmp_path, retries=3, timeout=41.2)
        with pytest.raises(MastUnavailable, match="after 3 attempts \\(HTTP 500\\)"):
            archive.search(program=1004, settings=settings)
        posts = self._posts(transport)
        assert len(posts) == 3
        assert all(p["timeout"] == 41.2 for p in posts)
        gets = [c for c in transport if c.get("method") == "GET"]
        assert gets and all(g["socket_default"] == 41.2 for g in gets)

    def test_http_400_is_a_query_error(
        self, transport: list[dict[str, Any]], tmp_path: Path
    ) -> None:
        transport[0]["status"]["POST"] = 400
        with pytest.raises(MastQueryError, match="unable to process the request"):
            archive.search(program=1004, settings=Settings(cache_dir=tmp_path))
        assert len(self._posts(transport)) == 1
