from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime, timedelta, timezone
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
    InvalidDatasetId,
    MastQueryError,
    MastUnavailable,
    RomanExplorerError,
    TruncatedSearchWarning,
    UnexpectedMastResponse,
)

from .fakes import (
    DATASET,
    DATASET_2,
    SKYCELL,
    FakeMast,
    default_table,
    http_error,
    product_table,
)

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
        assert query[COLS["level"]] == "2"  # MAST stores the level as a digit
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
        assert query[COLS["level"]] == "3"

    def test_limit(self, settings: Settings) -> None:
        archive.search(program=1, limit=7, settings=settings)
        assert _query()["limit"] == 7

    def test_result_at_the_limit_warns_even_from_cache(self, settings: Settings) -> None:
        # The fake MAST answers 2 rows: with limit=2 there may be more.
        for _ in range(2):  # MAST, then the search cache
            with pytest.warns(TruncatedSearchWarning, match="returned 2 rows, the limit"):
                archive.search(program=1, limit=2, settings=settings)
        assert len(FakeMast.queries) == 1

    @pytest.mark.parametrize(("n", "text"), [(0, "0 rows"), (1, "1 row"), (2, "2 rows")])
    def test_count_plural(self, n: int, text: str) -> None:
        assert archive._count(n, "row") == text

    def test_truncation_plural_one_row(self, settings: Settings) -> None:
        FakeMast.reset([default_table(1)])
        with pytest.warns(TruncatedSearchWarning, match=r"returned 1 row, the limit"):
            archive.search(program=1, limit=1, settings=settings)

    def test_result_under_the_limit_does_not_warn(
        self, settings: Settings, recwarn: pytest.WarningsRecorder
    ) -> None:
        archive.search(program=1, limit=3, settings=settings)
        assert not [w for w in recwarn if issubclass(w.category, TruncatedSearchWarning)]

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


# --- download ------------------------------------------------------------------------------

ASDF = f"{DATASET}_cal.asdf"


def _cached(settings: Settings, dataset: str = DATASET, name: str | None = None) -> Path:
    return settings.files_dir / dataset / (name or f"{dataset}_cal.asdf")


def _debris(directory: Path) -> list[Path]:
    """Anything left in ``directory`` other than complete files."""
    if not directory.exists():
        return []
    return [p for p in directory.rglob("*") if p.name.startswith(".download-") or ".part" in p.name]


class TestDownloadInput:
    def test_single_id(self, settings: Settings) -> None:
        (path,) = archive.download(DATASET, settings=settings)
        assert path == _cached(settings)
        assert path.read_bytes() == FakeMast.served(DATASET)[ASDF]
        assert FakeMast.product_queries == [DATASET]

    def test_only_the_science_file(self, settings: Settings) -> None:
        # the product list also has _segm.asdf, a catalog, a preview and a reference file
        archive.download(DATASET, settings=settings)
        assert [d["uri"] for d in FakeMast.downloads] == [f"roman/{DATASET}/{ASDF}"]

    def test_l3_skycell_id(self, settings: Settings) -> None:
        coadd = f"{SKYCELL}_coadd.asdf"
        FakeMast.files = {SKYCELL: {coadd: b"mosaic"}}
        (path,) = archive.download(SKYCELL.upper(), settings=settings)
        assert path == settings.files_dir / SKYCELL / coadd
        assert FakeMast.product_queries == [SKYCELL]

    def test_skycell_with_unknown_filter_is_rejected(self, settings: Settings) -> None:
        with pytest.raises(InvalidDatasetId, match="skycell filter") as excinfo:
            archive.download("r00001_p_v01001001001001_082m68x57y29_f999", settings=settings)
        assert excinfo.value.got == "f999"
        assert "visit_id" not in str(excinfo.value)
        assert not FakeMast.instances

    def test_level_from_the_search_table(self, settings: Settings) -> None:
        uncal, coadd = f"{DATASET}_uncal.asdf", f"{SKYCELL}_coadd.asdf"
        FakeMast.files = {DATASET: {ASDF: b"cal", uncal: b"raw"}, SKYCELL: {coadd: b"m"}}
        table = Table({COLS["dataset"]: [DATASET, SKYCELL], COLS["level"]: ["1", "3, 4"]})
        paths = archive.download(table, settings=settings)
        assert [p.name for p in paths] == [uncal, coadd]

    def test_level_list_in_column_uses_the_default(self, settings: Settings) -> None:
        # real exposures read "1, 2" (levels available): not a request for L1
        table = Table({COLS["dataset"]: [DATASET], COLS["level"]: ["1, 2"]})
        (path,) = archive.download(table, settings=settings)
        assert path.name == ASDF

    def test_level_the_table_was_searched_with(self, settings: Settings) -> None:
        uncal = f"{DATASET}_uncal.asdf"
        FakeMast.reset([Table({COLS["dataset"]: [DATASET], COLS["level"]: ["1, 2"]})])
        FakeMast.files = {DATASET: {ASDF: b"cal", uncal: b"raw"}}  # after reset()
        table = archive.search(program=1, level="L1", settings=settings)
        (path,) = archive.download(table, settings=settings)
        assert path.name == uncal

    def test_explicit_level(self, settings: Settings) -> None:
        uncal = f"{DATASET}_uncal.asdf"
        FakeMast.files = {DATASET: {ASDF: b"cal", uncal: b"raw"}}
        (path,) = archive.download(DATASET, level="L1", settings=settings)
        assert path.name == uncal

    def test_unknown_level(self, settings: Settings) -> None:
        with pytest.raises(ValueError, match="level must be one of"):
            archive.download(DATASET, level="L4", settings=settings)  # type: ignore[arg-type]

    def test_suffix_read_from_name_without_file_suffix_column(self, settings: Settings) -> None:
        table = product_table(DATASET, FakeMast.served(DATASET))
        table.remove_column("file_suffix")
        FakeMast.product_lists = {DATASET: table}
        (path,) = archive.download(DATASET, settings=settings)
        assert path.name == ASDF

    def test_list_keeps_input_order(self, settings: Settings) -> None:
        paths = archive.download([DATASET_2, DATASET], settings=settings)
        assert [p.parent.name for p in paths] == [DATASET_2, DATASET]

    def test_search_table(self, settings: Settings) -> None:
        table = Table({COLS["dataset"]: [DATASET, DATASET_2, DATASET]})
        paths = archive.download(table, settings=settings)
        assert [p.parent.name for p in paths] == [DATASET, DATASET_2]  # repeats dropped

    def test_ids_are_canonicalized(self, settings: Settings) -> None:
        (path,) = archive.download(f"  {DATASET.upper()} ", settings=settings)
        assert path.parent.name == DATASET
        assert FakeMast.product_queries == [DATASET]

    def test_several_products_in_mast_order(self, settings: Settings) -> None:
        FakeMast.files = {DATASET: {"b_cal.asdf": b"bb", "a_cal.asdf": b"a"}}
        paths = archive.download(DATASET, settings=settings)
        assert [p.name for p in paths] == ["b_cal.asdf", "a_cal.asdf"]

    def test_dest(self, settings: Settings, tmp_path: Path) -> None:
        paths = archive.download([DATASET, DATASET_2], tmp_path / "out", settings=settings)
        assert {p.parent for p in paths} == {tmp_path / "out"}
        assert all(p.is_file() for p in paths)

    @pytest.mark.parametrize("progress", [True, False])
    def test_progress_one_line_per_file(
        self,
        settings: Settings,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
        progress: bool,
    ) -> None:
        import io as stdio

        from astroquery import query as astroquery_query

        class _Tty(stdio.StringIO):
            def isatty(self) -> bool:
                return True

        original_bar = astroquery_query.ProgressBarOrSpinner
        headers: list[str] = []
        original = FakeMast.download_file

        def spy(self: FakeMast, uri: str, **kwargs: Any) -> Any:
            # what astroquery's _download_file does with verbose=True
            stream = _Tty()  # on a terminal the bar prints its header, then the bar
            with astroquery_query.ProgressBarOrSpinner(
                10, f"Downloading URL https://mast/{uri} to /tmp/.download-x/f ...", file=stream
            ):
                pass
            headers.append(stream.getvalue())
            return original(self, uri, **kwargs)

        monkeypatch.setattr(FakeMast, "download_file", spy)
        with caplog.at_level(logging.INFO, logger="roman_explorer.archive"):
            archive.download(DATASET, settings=settings, progress=progress)
        logged = [r.getMessage() for r in caplog.records if "downloading" in r.getMessage()]
        (header,) = headers
        if progress:
            assert "Downloading URL" not in header
            assert f"downloading {DATASET}_cal.asdf (1024 B)" in header  # after color codes
            assert logged == []
        else:
            assert len(logged) == 1
            assert logged[0].startswith(f"downloading {DATASET}_cal.asdf (")
        assert astroquery_query.ProgressBarOrSpinner is original_bar

    def test_progress_label_restored_on_error(self) -> None:
        from astroquery import query as astroquery_query

        original_bar = astroquery_query.ProgressBarOrSpinner
        with pytest.raises(RuntimeError), archive._astroquery_progress(True, "downloading f"):
            assert astroquery_query.ProgressBarOrSpinner is not original_bar
            raise RuntimeError("interrupted")
        assert astroquery_query.ProgressBarOrSpinner is original_bar

    def test_progress_astroquery_still_builds_its_bar_by_name(self) -> None:
        # If astroquery renames this, the label patch silently stops working.
        from astroquery import query as astroquery_query

        assert hasattr(astroquery_query, "ProgressBarOrSpinner")

    @pytest.mark.parametrize("progress", [True, False])
    def test_always_streams_progress_via_log_level(
        self, settings: Settings, monkeypatch: pytest.MonkeyPatch, progress: bool
    ) -> None:
        from astroquery import log as astroquery_log

        levels: list[int] = []
        original = FakeMast.download_file

        def spy(self: FakeMast, uri: str, **kwargs: Any) -> Any:
            levels.append(astroquery_log.getEffectiveLevel())
            return original(self, uri, **kwargs)

        monkeypatch.setattr(FakeMast, "download_file", spy)
        previous = astroquery_log.level
        astroquery_log.setLevel(logging.INFO)  # setLevel also clears the logging cache
        try:
            archive.download(DATASET, settings=settings, progress=progress)
        finally:
            restored = astroquery_log.level
            astroquery_log.setLevel(previous)
        # verbose=False would make astroquery read the whole file into memory
        assert [d["verbose"] for d in FakeMast.downloads] == [True]
        assert levels == [logging.INFO if progress else logging.WARNING]
        assert restored == logging.INFO  # restored by download

    def test_invalid_id_rejected_before_mast(self, settings: Settings) -> None:
        with pytest.raises(InvalidDatasetId):
            archive.download([DATASET, "r123_bad"], settings=settings)
        assert not FakeMast.instances

    @pytest.mark.parametrize("products", [[], Table({"foo": [1]})])
    def test_nothing_to_download(self, settings: Settings, products: Any) -> None:
        with pytest.raises(ValueError):
            archive.download(products, settings=settings)
        assert not FakeMast.instances


class TestDownloadCache:
    def test_complete_file_is_skipped(
        self, settings: Settings, caplog: pytest.LogCaptureFixture
    ) -> None:
        archive.download(DATASET, settings=settings)
        with caplog.at_level(logging.INFO, logger="roman_explorer.archive"):
            (path,) = archive.download(DATASET, settings=settings)
        assert len(FakeMast.downloads) == 1  # 0 downloads on the second call
        assert path.is_file()
        assert "already downloaded" in caplog.text

    def test_partial_file_is_downloaded_again(self, settings: Settings) -> None:
        path = _cached(settings)
        path.parent.mkdir(parents=True)
        path.write_bytes(b"as")  # left by an older, interrupted download
        archive.download(DATASET, settings=settings)
        assert len(FakeMast.downloads) == 1
        assert path.read_bytes() == FakeMast.served(DATASET)[ASDF]

    def test_no_size_from_mast_downloads_again(self, settings: Settings) -> None:
        table = product_table(DATASET, FakeMast.served(DATASET))
        table["size"] = [0] * len(table)
        FakeMast.product_lists = {DATASET: table}
        archive.download(DATASET, settings=settings)
        archive.download(DATASET, settings=settings)
        assert len(FakeMast.downloads) == 2

    def test_size_mismatch_keeps_nothing(self, settings: Settings) -> None:
        FakeMast.download_outcomes = ["short"]
        with pytest.raises(UnexpectedMastResponse, match="MAST reports 1024"):
            archive.download(DATASET, settings=settings)
        assert not _cached(settings).exists()
        assert _debris(settings.files_dir) == []
        assert len(FakeMast.downloads) == 1  # not retried

    def test_size_mismatch_keeps_the_old_complete_file_untouched(self, settings: Settings) -> None:
        # a stale file of the wrong size is only replaced by a complete one
        path = _cached(settings)
        path.parent.mkdir(parents=True)
        path.write_bytes(b"old")
        FakeMast.download_outcomes = ["short"]
        with pytest.raises(UnexpectedMastResponse):
            archive.download(DATASET, settings=settings)
        assert path.read_bytes() == b"old"

    def test_stale_workdirs_are_removed(self, settings: Settings, clock: Clock) -> None:
        import os

        directory = _cached(settings).parent
        old, recent = directory / ".download-old", directory / ".download-recent"
        for workdir in (old, recent):
            workdir.mkdir(parents=True)
            (workdir / "x.asdf").write_bytes(b"partial")
        now = clock.now.timestamp()
        os.utime(old, (now - 2 * 86400, now - 2 * 86400))
        os.utime(recent, (now - 60, now - 60))
        archive.download(DATASET, settings=settings)
        assert not old.exists()
        assert recent.exists()  # may belong to a download running in parallel

    def test_download_goes_through_a_private_directory(self, settings: Settings) -> None:
        archive.download(DATASET, settings=settings)
        local = FakeMast.downloads[0]["local_path"]
        assert local.parent.parent == _cached(settings).parent
        assert local.parent.name.startswith(".download-")
        assert FakeMast.downloads[0]["cache"] is False
        assert _debris(settings.files_dir) == []


class TestDownloadRetry:
    def test_interrupted_then_success(self, settings: Settings) -> None:
        FakeMast.download_outcomes = [requests.ConnectionError("reset"), requests.Timeout("slow")]
        (path,) = archive.download(DATASET, settings=settings)
        assert len(FakeMast.downloads) == 3
        assert path.read_bytes() == FakeMast.served(DATASET)[ASDF]
        assert _debris(settings.files_dir) == []

    @pytest.mark.parametrize(
        "error",
        [
            requests.exceptions.ChunkedEncodingError("Connection broken: IncompleteRead"),
            requests.exceptions.ContentDecodingError("bad gzip"),
        ],
    )
    def test_stream_cut_mid_transfer_is_retried(
        self, settings: Settings, error: BaseException
    ) -> None:
        # what requests raises when the connection drops while streaming the body
        FakeMast.download_outcomes = [error]
        (path,) = archive.download(DATASET, settings=settings)
        assert len(FakeMast.downloads) == 2
        assert path.read_bytes() == FakeMast.served(DATASET)[ASDF]
        assert _debris(settings.files_dir) == []

    def test_http_503_status_is_retried(self, settings: Settings) -> None:
        FakeMast.download_outcomes = [
            ("ERROR", "HTTPError: 503 Server Error: Service Unavailable for url: x")
        ]
        archive.download(DATASET, settings=settings)
        assert len(FakeMast.downloads) == 2

    def test_exhausted(self, settings: Settings) -> None:
        FakeMast.download_outcomes = [requests.Timeout("slow")] * 5
        with pytest.raises(MastUnavailable, match="after 5 attempts"):
            archive.download(DATASET, settings=settings)
        assert not _cached(settings).exists()
        assert _debris(settings.files_dir) == []

    @pytest.mark.parametrize("status", [401, 403])
    def test_auth_status(self, settings: Settings, status: int) -> None:
        FakeMast.download_outcomes = [
            ("ERROR", f"HTTPError: {status} Client Error: Unauthorized for url: x")
        ]
        with pytest.raises(AuthRequired):
            archive.download(DATASET, settings=settings)
        assert len(FakeMast.downloads) == 1

    def test_404_status(self, settings: Settings) -> None:
        FakeMast.download_outcomes = [
            ("ERROR", "HTTPError: 404 Client Error: Not Found for url: x")
        ]
        with pytest.raises(MastQueryError, match="HTTP 404"):
            archive.download(DATASET, settings=settings)
        assert len(FakeMast.downloads) == 1

    def test_error_without_http_status_is_retried(self, settings: Settings) -> None:
        FakeMast.download_outcomes = [("ERROR", "File was not downloaded")]
        archive.download(DATASET, settings=settings)
        assert len(FakeMast.downloads) == 2

    def test_product_list_is_retried(self, settings: Settings) -> None:
        FakeMast.product_lists = {DATASET: http_error(502)}
        with pytest.raises(MastUnavailable):
            archive.download(DATASET, settings=settings)
        assert FakeMast.product_queries == [DATASET] * 5

    def test_token_reaches_the_client(
        self, settings: Settings, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("MAST_API_TOKEN", FAKE_TOKEN)
        archive.download(DATASET, settings=settings)
        assert FakeMast.instances[0].mast_token == FAKE_TOKEN

    def test_socket_timeout_during_download(
        self, settings: Settings, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import socket

        seen: list[float | None] = []
        original = FakeMast.download_file

        def spy(self: FakeMast, uri: str, **kwargs: Any) -> Any:
            seen.append(socket.getdefaulttimeout())
            return original(self, uri, **kwargs)

        monkeypatch.setattr(FakeMast, "download_file", spy)
        archive.download(DATASET, settings=Settings(cache_dir=settings.cache_dir, timeout=33))
        assert seen == [33]


class TestDownloadProducts:
    def test_no_product_at_all(self, settings: Settings) -> None:
        # what astroquery returns when MAST lists nothing: a table without columns
        FakeMast.product_lists = {DATASET: Table()}
        with pytest.raises(MastQueryError, match=f"no L2 product .* for dataset {DATASET}"):
            archive.download(DATASET, settings=settings)

    def test_duplicate_file_names_downloaded_once(self, settings: Settings) -> None:
        table = product_table(DATASET, FakeMast.served(DATASET))
        FakeMast.product_lists = {DATASET: Table(table[[0, 0, 1]])}
        paths = archive.download(DATASET, settings=settings)
        assert len(paths) == 1
        assert len(FakeMast.downloads) == 1

    def test_no_asdf_product(self, settings: Settings) -> None:
        FakeMast.files = {DATASET: {}}  # only segm/catalog/preview/reference files listed
        with pytest.raises(
            MastQueryError, match=rf"no L2 product \(_cal\.asdf\) for dataset {DATASET}"
        ):
            archive.download(DATASET, settings=settings)

    def test_unreadable_product_list(self, settings: Settings) -> None:
        FakeMast.product_lists = {DATASET: KeyError("filename")}
        with pytest.raises(UnexpectedMastResponse, match=f"product list for {DATASET}"):
            archive.download(DATASET, settings=settings)

    def test_missing_filename_column(self, settings: Settings) -> None:
        table = product_table(DATASET, FakeMast.served(DATASET))
        table.rename_column("filename", "name")
        FakeMast.product_lists = {DATASET: table}
        with pytest.raises(UnexpectedMastResponse):
            archive.download(DATASET, settings=settings)


def test_download_error_parsing() -> None:
    err = archive._download_error("HTTPError: 429 Client Error: Too Many Requests for url: x")
    assert isinstance(err, requests.HTTPError) and archive._is_transient(err)
    assert isinstance(archive._download_error(""), ConnectionError)


def test_search_then_download_then_open(
    settings: Settings, roman_files: Callable[[str], Path]
) -> None:
    from roman_explorer.io import open_image

    l2 = roman_files("l2").read_bytes()
    FakeMast.reset([Table({COLS["dataset"]: [DATASET]})])
    FakeMast.files = {DATASET: {ASDF: l2}}
    table = archive.search(program=1, settings=settings)
    (path,) = archive.download(table, settings=settings)
    image = open_image(path)
    assert image.level == "L2"
    assert image.data.shape == (64, 64)


# --- since and with_size (SPEC-20261209-0845-release-pypi) ----------------------------------


def dated_table(*starts: str) -> Table:
    """A search result whose rows started at ``starts`` (MAST's text form)."""
    table = default_table(len(starts))
    table[COLS["date"]] = list(starts)
    return table


class TestSince:
    def test_since_keeps_only_observations_from_the_date(self, settings: Settings) -> None:
        FakeMast.reset(
            [
                dated_table(
                    "2026-10-31T23:59:59.9000000",
                    "2026-11-01T00:00:00.0000000",
                    "2026-11-09 11:58:00.517",
                )
            ]
        )
        table = archive.search(program=1, since="2026-11-01", settings=settings)
        assert _query()[COLS["date"]] == ">=2026-11-01T00:00:00"
        assert list(table[archive.OBS_DATE_COLUMN]) == [
            "2026-11-01T00:00:00",
            "2026-11-09T11:58:00",
        ]

    def test_since_checked_again_when_mast_ignores_it(
        self, settings: Settings, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from . import fakes

        monkeypatch.setattr(fakes, "apply_comparisons", lambda table, criteria: table)
        FakeMast.reset([dated_table("2025-01-01T00:00:00", "", "2026-12-01T08:00:00")])
        table = archive.search(program=1, since=date(2026, 11, 1), settings=settings)
        assert list(table[archive.OBS_DATE_COLUMN]) == ["2026-12-01T08:00:00"]

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (date(2026, 11, 1), "2026-11-01T00:00:00"),
            (datetime(2026, 11, 1, 12, 30), "2026-11-01T12:30:00"),
            (datetime(2026, 11, 1, 2, tzinfo=timezone(timedelta(hours=2))), "2026-11-01T00:00:00"),
            (" 2026-11-01 ", "2026-11-01T00:00:00"),
            ("2026-11-01T12:00:00Z", "2026-11-01T12:00:00"),
            ("2026-11-01T02:00:00+02:00", "2026-11-01T00:00:00"),
        ],
    )
    def test_since_forms(self, value: Any, expected: str) -> None:
        assert archive._since(value) == expected

    @pytest.mark.parametrize("value", ["yesterday", "2026-13-01", "", 20261101])
    def test_since_invalid(self, settings: Settings, value: Any) -> None:
        with pytest.raises(ValueError, match="since must be"):
            archive.search(program=1, since=value, settings=settings)
        assert FakeMast.queries == []

    def test_since_in_the_cache_key(self, settings: Settings) -> None:
        archive.search(program=1, settings=settings)
        archive.search(program=1, since="2026-11-01", settings=settings)
        assert len(FakeMast.queries) == 2  # a different search, not served from cache
        archive.search(program=1, since=date(2026, 11, 1), settings=settings)
        assert len(FakeMast.queries) == 2  # the same instant: served from cache
        archive.search(program=1, since="2026-11-02", settings=settings)
        assert len(FakeMast.queries) == 3

    def test_cache_key_without_since_unchanged(self) -> None:
        params = archive._normalize(
            target=None,
            ra=None,
            dec=None,
            radius="3 arcmin",
            program=1,
            filter_=None,
            level="L2",
            limit=5000,
        )
        # the keys of searches cached before since and with_size existed
        assert set(params) == {
            "mission",
            "target",
            "ra",
            "dec",
            "radius_arcsec",
            "program",
            "filter",
            "level",
            "limit",
        }

    def test_obs_date_added_without_since(self, settings: Settings) -> None:
        FakeMast.reset([dated_table("2026-11-09T11:58:00.5170000", "2026-11-10T00:01:52.486")])
        table = archive.search(program=1, settings=settings)
        assert COLS["date"] not in _query()
        assert list(table[archive.OBS_DATE_COLUMN]) == [
            "2026-11-09T11:58:00",
            "2026-11-10T00:01:52",
        ]

    def test_since_left_to_mast_without_a_date_column(self, settings: Settings) -> None:
        table = archive.search(program=1, since="2026-11-01", settings=settings)
        assert _query()[COLS["date"]] == ">=2026-11-01T00:00:00"
        assert len(table) == 2
        assert archive.OBS_DATE_COLUMN not in table.colnames


class TestSize:
    def test_no_product_list_without_with_size(self, settings: Settings) -> None:
        table = archive.search(program=1, settings=settings)
        assert FakeMast.product_queries == []
        assert archive.SIZE_COLUMN not in table.colnames

    def test_with_size_adds_the_science_file_size(self, settings: Settings) -> None:
        table = archive.search(program=1, with_size=True, settings=settings)
        datasets = [str(d) for d in table[COLS["dataset"]]]
        assert FakeMast.product_queries == datasets
        # the _cal.asdf served by the fake (1024 bytes), not the other products (10 bytes)
        assert list(table[archive.SIZE_COLUMN]) == [1024, 1024]

    def test_with_size_uses_the_level(self, settings: Settings) -> None:
        FakeMast.reset([Table({COLS["dataset"]: [DATASET], COLS["level"]: ["1, 2"]})])
        FakeMast.files[DATASET] = {
            f"{DATASET}_uncal.asdf": b"u" * 300,
            f"{DATASET}_cal.asdf": b"c" * 100,
        }
        table = archive.search(program=1, level="L1", with_size=True, settings=settings)
        assert list(table[archive.SIZE_COLUMN]) == [300]

    def test_repeated_dataset_sized_once(self, settings: Settings) -> None:
        FakeMast.reset([Table({COLS["dataset"]: [DATASET, DATASET, DATASET_2]})])
        table = archive.search(program=1, with_size=True, settings=settings)
        assert FakeMast.product_queries == [DATASET, DATASET_2]
        assert list(table[archive.SIZE_COLUMN]) == [1024, 1024, 1024]

    def test_missing_size_is_masked_and_warned(
        self, settings: Settings, caplog: pytest.LogCaptureFixture
    ) -> None:
        FakeMast.reset([Table({COLS["dataset"]: [DATASET, DATASET_2]})])
        FakeMast.product_lists[DATASET] = Table()  # MAST lists no product
        with caplog.at_level(logging.WARNING, logger="roman_explorer"):
            table = archive.search(program=1, with_size=True, settings=settings)
        sizes = table[archive.SIZE_COLUMN]
        assert bool(sizes.mask[0]) and not bool(sizes.mask[1])
        assert sizes[1] == 1024
        assert f"no size for {DATASET}" in caplog.text

    def test_size_when_mast_is_down_fails_the_search(self, settings: Settings) -> None:
        FakeMast.product_lists[default_table()[COLS["dataset"]][0]] = http_error(503)
        with pytest.raises(MastUnavailable):
            archive.search(program=1, with_size=True, settings=settings)

    def test_with_size_cached_separately_with_its_sizes(self, settings: Settings) -> None:
        archive.search(program=1, settings=settings)
        first = archive.search(program=1, with_size=True, settings=settings)
        assert len(FakeMast.queries) == 2
        again = archive.search(program=1, with_size=True, settings=settings)
        assert len(FakeMast.queries) == 2  # from the cache
        assert len(FakeMast.product_queries) == 2  # sizes not fetched again
        assert list(again[archive.SIZE_COLUMN]) == list(first[archive.SIZE_COLUMN])

    def test_empty_result_with_size(self, settings: Settings) -> None:
        FakeMast.reset([default_table(0)])
        table = archive.search(program=1, with_size=True, settings=settings)
        assert len(table) == 0 and archive.SIZE_COLUMN in table.colnames
        assert FakeMast.product_queries == []
