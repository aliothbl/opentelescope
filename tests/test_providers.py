"""Mission registry and the MAST provider for JWST and Hubble (offline, fake MAST)."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from astropy.table import Table
from astropy.time import Time
from tenacity import wait_none

from roman_explorer import archive, providers
from roman_explorer.config import Settings
from roman_explorer.errors import (
    CatalogFallbackWarning,
    MastQueryError,
    MastUnavailable,
    MissionNotAvailable,
    TruncatedSearchWarning,
)
from roman_explorer.providers import mast as mast_provider
from roman_explorer.providers import registry

from .fakes import FakeMast, http_error

JWST_DATASET = "jw01345-o001_t021_nircam_clear-f200w"
HST_DATASET = "jbtaa0010"


class FakeObservations:
    """Stands in for ``astroquery.mast.Observations`` (the CAOM catalog)."""

    def __init__(self) -> None:
        self.queries: list[dict[str, Any]] = []
        self.outcomes: list[Table | BaseException] = []

    def query_criteria(self, **kwargs: Any) -> Table:
        self.queries.append(kwargs)
        if self.outcomes:
            outcome = self.outcomes.pop(0)
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome
        return caom_table(0)


@pytest.fixture(autouse=True)
def fake_mast(monkeypatch: pytest.MonkeyPatch) -> Iterator[type[FakeMast]]:
    FakeMast.reset()
    monkeypatch.setattr(archive, "MastMissions", FakeMast)
    monkeypatch.setattr(archive, "_wait", wait_none())
    yield FakeMast


@pytest.fixture(autouse=True)
def caom(monkeypatch: pytest.MonkeyPatch) -> FakeObservations:
    fake = FakeObservations()
    monkeypatch.setattr(mast_provider, "Observations", fake)
    return fake


def caom_table(n: int = 2, *, hap: int = 0) -> Table:
    """A CAOM answer: ``n`` classic HST datasets, then ``hap`` HAP products."""
    ids = [f"jbtaa00{i}0" for i in range(1, n + 1)]
    ids += [f"hst_12451_0{i}_acs_wfc_f606w_jbtaa0{i}" for i in range(hap)]
    total = len(ids)
    return Table(
        {
            "obs_id": ids,
            "obsid": [str(24836300 + i) for i in range(total)],
            "target_name": ["NGC-147"] * total,
            "instrument_name": ["ACS/WFC"] * total,
            "filters": ["F606W"] * total,
            "proposal_id": ["12451"] * total,
            "s_ra": [8.3] * total,
            "s_dec": [48.5] * total,
            "t_min": [55800.5] * total,
            "t_exptime": [500.0] * total,
            "dataproduct_type": ["image"] * total,
        }
    )


def empty_hst_table() -> Table:
    return hst_table(0)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(cache_dir=tmp_path / "cache", retries=3, max_wait=600)


def jwst_table(n: int = 2) -> Table:
    return Table(
        {
            "fileSetName": [f"jw01345-o001_t02{i}_nircam_clear-f200w" for i in range(n)],
            "program": [1345] * n,
            "instrume": ["NIRCAM"] * n,
            "opticalElements": ["F200W;CLEAR"] * n,
            "productLevel": ["3"] * n,
        }
    )


def hst_table(n: int = 2) -> Table:
    return Table(
        {
            "sci_data_set_name": [f"JBTAA00{i}0" for i in range(1, n + 1)],
            "sci_pep_id": [12451] * n,
            "sci_instrume": ["ACS"] * n,
            "sci_spec_1234": ["F606W"] * n,
        }
    )


def fits_products(dataset: str, names: list[str]) -> Table:
    return Table(
        {
            "product_key": [f"{dataset}_{n}" for n in names],
            "dataset": [dataset] * len(names),
            "filename": names,
            "uri": [f"mast/{dataset}/{n}" for n in names],
            "size": [len(FakeMast.served(dataset).get(n, b"0" * 10)) for n in names],
        }
    )


def _query() -> dict[str, Any]:
    (query,) = FakeMast.queries
    return query


class TestRegistry:
    def test_registry_available_and_planned(self) -> None:
        listed = {m.name: m.status for m in providers.missions()}
        assert {k for k, v in listed.items() if v == "available"} == {"roman", "jwst", "hst"}
        assert {"tess", "gaia", "euclid", "sdss", "rubin"} <= {
            k for k, v in listed.items() if v == "planned"
        }
        # available first
        assert [m.available for m in providers.missions()][:3] == [True, True, True]

    def test_registry_aliases_and_case(self) -> None:
        assert providers.get_mission("Hubble").name == "hst"
        assert providers.get_mission("JWST").name == "jwst"

    @pytest.mark.parametrize("name", ["tess", "gaia", "euclid", "sdss", "rubin"])
    def test_registry_planned_raises(self, name: str) -> None:
        with pytest.raises(MissionNotAvailable, match="planned"):
            providers.get_mission(name)

    def test_registry_unknown_raises(self) -> None:
        with pytest.raises(MissionNotAvailable, match="unknown mission"):
            providers.search("spitzer", program=1)


class TestSearch:
    def test_search_jwst_maps_columns(self, settings: Settings) -> None:
        FakeMast.outcomes = [jwst_table()]
        table = providers.search(
            "jwst",
            program=1345,
            instrument="nircam",
            filter="f200w",
            level="L3",
            settings=settings,
        )
        assert len(table) == 2
        query = _query()
        assert query["program"] == 1345
        assert query["instrume"] == "*NIRCAM*"
        assert query["opticalElements"] == "*F200W*"
        assert query["productLevel"] == "3"
        assert query["exp_type"] == "*IMAGE*"
        assert FakeMast.instances[-1].mission == "jwst"
        assert table.meta["roman_explorer"]["mission"] == "jwst"

    def test_search_hst_has_no_level_criterion(self, settings: Settings) -> None:
        FakeMast.outcomes = [hst_table()]
        providers.search("hst", program=12451, filter="F606W", level="L3", settings=settings)
        query = _query()
        assert query["sci_pep_id"] == 12451
        assert query["sci_obs_type"] == "IMAGE"
        assert "productLevel" not in query
        assert FakeMast.instances[-1].mission == "hst"

    def test_search_target_position(self, settings: Settings) -> None:
        FakeMast.outcomes = [jwst_table()]
        providers.search("jwst", target="  M16 ", radius="2 arcmin", settings=settings)
        query = _query()
        assert query["object_names"] == "M16"
        assert query["radius"].to_value("arcsec") == pytest.approx(120)

    def test_search_cache_per_mission(self, settings: Settings) -> None:
        FakeMast.outcomes = [jwst_table(), hst_table()]
        providers.search("jwst", program=1345, settings=settings)
        providers.search("jwst", program=1345, settings=settings)  # cached
        providers.search("hst", program=1345, settings=settings)  # other mission
        assert len(FakeMast.queries) == 2

    def test_search_roman_cache_key_unchanged(self, settings: Settings) -> None:
        providers.search("roman", program=1, settings=settings)
        params = archive._normalize(
            target=None,
            ra=None,
            dec=None,
            radius="3 arcmin",
            program=1,
            filter_=None,
            level="L2",
            limit=archive.DEFAULT_LIMIT,
        )
        assert (settings.searches_dir / f"{archive._cache_key(params)}.ecsv").is_file()
        assert FakeMast.instances[-1].mission == "roman_wfi"

    def test_search_retries_then_unavailable(self, settings: Settings) -> None:
        FakeMast.outcomes = [http_error(503)] * 3
        with pytest.raises(MastUnavailable):
            providers.search("jwst", program=1345, settings=settings)
        assert len(FakeMast.queries) == 3

    def test_search_hst_empty_falls_back_to_caom(
        self, settings: Settings, caom: FakeObservations
    ) -> None:
        FakeMast.outcomes = [empty_hst_table()]
        caom.outcomes = [caom_table(2, hap=3)]
        with pytest.warns(CatalogFallbackWarning, match="Observations catalog"):
            table = providers.search(
                "hst",
                target="NGC 147",
                program=12451,
                instrument="acs",
                filter="f606w",
                limit=10,
                settings=settings,
            )
        (query,) = caom.queries
        assert query["obs_collection"] == "HST"
        assert query["dataproduct_type"] == "image"
        assert query["proposal_id"] == "12451"
        assert query["instrument_name"] == "*ACS*"
        assert query["filters"] == "*F606W*"
        assert query["objectname"] == "NGC 147"
        assert query["radius"].to_value("arcsec") == pytest.approx(180)
        assert query["pagesize"] == 30
        # HAP rows dropped, names and types as in a mission search
        assert list(table["sci_data_set_name"]) == ["JBTAA0010", "JBTAA0020"]
        assert list(table["sci_pep_id"]) == [12451, 12451]
        assert table["sci_start_time"][0] == "2011-08-27T12:00:00.000"  # MJD 55800.5
        assert table.meta["roman_explorer"]["source"] == "caom"
        assert table.meta["roman_explorer"]["mission"] == "hst"

    def test_search_hst_fallback_respects_limit(
        self, settings: Settings, caom: FakeObservations
    ) -> None:
        FakeMast.outcomes = [empty_hst_table()]
        caom.outcomes = [caom_table(5)]
        with pytest.warns(CatalogFallbackWarning), pytest.warns(TruncatedSearchWarning):
            table = providers.search("hst", program=12451, limit=3, settings=settings)
        assert len(table) == 3

    def test_search_hst_fallback_nothing_anywhere(
        self, settings: Settings, caom: FakeObservations
    ) -> None:
        FakeMast.outcomes = [empty_hst_table()]
        with pytest.warns(CatalogFallbackWarning):
            table = providers.search("hst", program=99999, settings=settings)
        assert len(table) == 0
        assert "sci_data_set_name" in table.colnames
        assert len(caom.queries) == 1

    def test_search_hst_rows_skip_caom(self, settings: Settings, caom: FakeObservations) -> None:
        FakeMast.outcomes = [hst_table()]
        providers.search("hst", program=12451, settings=settings)
        assert caom.queries == []
        assert FakeMast.queries  # the mission search answered

    def test_search_jwst_empty_has_no_fallback(
        self, settings: Settings, caom: FakeObservations
    ) -> None:
        FakeMast.outcomes = [jwst_table(0)]
        table = providers.search("jwst", program=1345, settings=settings)
        assert len(table) == 0
        assert caom.queries == []

    def test_search_hst_fallback_cached(self, settings: Settings, caom: FakeObservations) -> None:
        FakeMast.outcomes = [empty_hst_table()]
        caom.outcomes = [caom_table(1)]
        with pytest.warns(CatalogFallbackWarning):
            providers.search("hst", program=12451, settings=settings)
        again = providers.search("hst", program=12451, settings=settings)
        assert list(again["sci_data_set_name"]) == ["JBTAA0010"]
        assert len(caom.queries) == 1
        assert len(FakeMast.queries) == 1

    def test_search_hst_fallback_retries(self, settings: Settings, caom: FakeObservations) -> None:
        FakeMast.outcomes = [empty_hst_table()]
        caom.outcomes = [http_error(503), caom_table(1)]
        with pytest.warns(CatalogFallbackWarning):
            table = providers.search("hst", program=12451, settings=settings)
        assert len(table) == 1
        assert len(caom.queries) == 2

    def test_search_truncation_plural_one_row(self, settings: Settings) -> None:
        FakeMast.outcomes = [hst_table(1)]
        with pytest.warns(TruncatedSearchWarning, match=r"returned 1 row, the limit"):
            providers.search("hst", program=12451, limit=1, settings=settings)

    def test_search_validates_arguments(self, settings: Settings) -> None:
        with pytest.raises(ValueError, match="level"):
            providers.search("jwst", program=1, level="L9", settings=settings)
        with pytest.raises(ValueError, match="filter"):
            providers.search("jwst", filter="F200W; DROP", settings=settings)
        with pytest.raises(ValueError, match="WFI"):
            providers.search("roman", program=1, instrument="NIRCAM", settings=settings)


class TestDownload:
    def _serve(self, dataset: str, names: list[str]) -> None:
        FakeMast.files[dataset] = {n: n.encode() * 20 for n in names}
        FakeMast.product_lists[dataset] = fits_products(dataset, [*names, "x_asn.fits"])

    def test_download_jwst_picks_level_file(self, settings: Settings, tmp_path: Path) -> None:
        names = [f"{JWST_DATASET}_i2d.fits", f"{JWST_DATASET}_segm.fits"]
        self._serve(JWST_DATASET, names)
        paths = providers.download(
            "jwst", JWST_DATASET, tmp_path / "out", level="L3", settings=settings, progress=False
        )
        assert [p.name for p in paths] == [f"{JWST_DATASET}_i2d.fits"]
        assert paths[0].read_bytes() == names[0].encode() * 20
        assert len(FakeMast.downloads) == 1

    def test_download_hst_prefers_cte_corrected(self, settings: Settings, tmp_path: Path) -> None:
        names = [f"{HST_DATASET}_flt.fits", f"{HST_DATASET}_flc.fits", f"{HST_DATASET}_raw.fits"]
        self._serve(HST_DATASET, names)
        paths = providers.download(
            "hst", [HST_DATASET], tmp_path, settings=settings, progress=False
        )
        assert [p.name for p in paths] == [f"{HST_DATASET}_flc.fits"]

    def test_download_level_from_search_table(self, settings: Settings) -> None:
        FakeMast.outcomes = [jwst_table(1)]
        table = providers.search("jwst", program=1345, level="L3", settings=settings)
        dataset = str(table["fileSetName"][0])
        self._serve(dataset, [f"{dataset}_i2d.fits", f"{dataset}_cal.fits"])
        (path,) = providers.download("jwst", table, settings=settings, progress=False)
        assert path.name.endswith("_i2d.fits")
        assert path.parent == settings.files_dir / dataset

    def test_download_from_caom_fallback_table(
        self, settings: Settings, caom: FakeObservations
    ) -> None:
        FakeMast.outcomes = [empty_hst_table()]
        caom.outcomes = [caom_table(1)]
        with pytest.warns(CatalogFallbackWarning):
            table = providers.search("hst", program=12451, level="L3", settings=settings)
        dataset = str(table["sci_data_set_name"][0])
        lower = dataset.lower()
        self._serve(dataset, [f"{lower}_drz.fits", f"{lower}_drc.fits", f"{lower}_flt.fits"])
        (path,) = providers.download("hst", table, settings=settings, progress=False)
        assert path.name == f"{lower}_drc.fits"
        assert FakeMast.product_queries == [dataset]

    def test_download_missing_level(self, settings: Settings, tmp_path: Path) -> None:
        self._serve(HST_DATASET, [f"{HST_DATASET}_raw.fits"])
        with pytest.raises(MastQueryError, match=r"_drc\.fits or _drz\.fits"):
            providers.download(
                "hst", HST_DATASET, tmp_path, level="L3", settings=settings, progress=False
            )

    def test_download_rejects_other_mission_table(self, settings: Settings) -> None:
        FakeMast.outcomes = [hst_table(1)]
        table = providers.search("hst", program=1, settings=settings)
        table["fileSetName"] = ["x"]
        with pytest.raises(ValueError, match="hst search"):
            providers.download("jwst", table, settings=settings)

    def test_download_rejects_bad_names(self, settings: Settings) -> None:
        with pytest.raises(ValueError, match="invalid"):
            providers.download("jwst", "a/b", settings=settings)
        with pytest.raises(ValueError, match="no dataset"):
            providers.download("jwst", [], settings=settings)


# --- since and with_size (SPEC-20261209-0845-release-pypi) ----------------------------------


class TestSinceAndSize:
    def test_since_jwst(self, settings: Settings) -> None:
        table = jwst_table(3)
        table["date_obs"] = [
            "2022-06-03T09:00:51.9410000",
            "2022-06-11T03:02:00.9440000",
            "2023-01-02T00:00:00.0000000",
        ]
        FakeMast.outcomes = [table]
        found = providers.search("jwst", program=1345, since="2022-06-04", settings=settings)
        assert _query()["date_obs"] == ">=2022-06-04T00:00:00"
        assert list(found[archive.OBS_DATE_COLUMN]) == [
            "2022-06-11T03:02:00",
            "2023-01-02T00:00:00",
        ]

    def test_since_hst_mission_search(self, settings: Settings) -> None:
        table = hst_table(2)
        table["sci_start_time"] = ["2011-08-27 12:00:00", "2019-03-01 10:00:00"]
        FakeMast.outcomes = [table]
        found = providers.search("hst", program=12451, since="2015-01-01", settings=settings)
        assert _query()["sci_start_time"] == ">=2015-01-01T00:00:00"
        assert list(found["sci_data_set_name"]) == ["JBTAA0020"]

    @pytest.mark.parametrize(("since", "rows"), [("2011-08-27T06:00:00", 2), ("2011-08-28", 0)])
    def test_since_hst_caom_fallback(
        self, settings: Settings, caom: FakeObservations, since: str, rows: int
    ) -> None:
        FakeMast.outcomes = [empty_hst_table()]
        caom.outcomes = [caom_table(2)]  # t_min 55800.5 = 2011-08-27T12:00:00
        with pytest.warns(CatalogFallbackWarning):
            found = providers.search("hst", program=12451, since=since, settings=settings)
        low, high = caom.queries[0]["t_min"]
        assert low == pytest.approx(Time(since).mjd)
        assert high > 90000
        assert len(found) == rows  # rows before since dropped even if CAOM returns them
        if rows:
            assert list(found[archive.OBS_DATE_COLUMN]) == ["2011-08-27T12:00:00"] * 2

    def test_since_roman_through_providers(self, settings: Settings) -> None:
        providers.search("roman", program=1, since="2026-11-01", settings=settings)
        assert _query()[archive._COLUMNS["date"]] == ">=2026-11-01T00:00:00"

    def test_since_in_the_provider_cache_key(self, settings: Settings) -> None:
        FakeMast.outcomes = [jwst_table(), jwst_table()]
        providers.search("jwst", program=1345, settings=settings)
        providers.search("jwst", program=1345, since="2022-01-01", settings=settings)
        assert len(FakeMast.queries) == 2
        providers.search("jwst", program=1345, since="2022-01-01", settings=settings)
        assert len(FakeMast.queries) == 2

    def test_since_without_a_date_column_is_refused(self, settings: Settings) -> None:
        columns = {k: v for k, v in registry.JWST.columns.items() if k != "date"}
        mission = dataclasses.replace(registry.JWST, columns=columns)
        with pytest.raises(ValueError, match="since is not supported"):
            mast_provider.MastProvider().search(
                mission, program=1, since="2026-01-01", settings=settings
            )

    def test_no_product_list_without_with_size(self, settings: Settings) -> None:
        FakeMast.outcomes = [jwst_table()]
        found = providers.search("jwst", program=1345, level="L3", settings=settings)
        assert FakeMast.product_queries == []
        assert archive.SIZE_COLUMN not in found.colnames

    def test_with_size_jwst(self, settings: Settings) -> None:
        FakeMast.outcomes = [jwst_table(2)]
        for i in range(2):
            ds = f"jw01345-o001_t02{i}_nircam_clear-f200w"
            FakeMast.files[ds] = {f"{ds}_i2d.fits": b"i" * (2000 + i), f"{ds}_cal.fits": b"c"}
            FakeMast.product_lists[ds] = fits_products(ds, [f"{ds}_cal.fits", f"{ds}_i2d.fits"])
        found = providers.search(
            "jwst", program=1345, level="L3", with_size=True, settings=settings
        )
        assert list(found[archive.SIZE_COLUMN]) == [2000, 2001]
        assert FakeMast.instances[-1].mission == "jwst"

    def test_with_size_hst_caom_fallback(self, settings: Settings, caom: FakeObservations) -> None:
        FakeMast.outcomes = [empty_hst_table()]
        caom.outcomes = [caom_table(1)]
        ds = "JBTAA0010"
        FakeMast.files[ds] = {"jbtaa0010_flc.fits": b"f" * 4321}
        FakeMast.product_lists[ds] = fits_products(ds, ["jbtaa0010_flc.fits", "jbtaa0010_raw.fits"])
        with pytest.warns(CatalogFallbackWarning):
            found = providers.search("hst", program=12451, with_size=True, settings=settings)
        assert FakeMast.product_queries == [ds]
        assert list(found[archive.SIZE_COLUMN]) == [4321]

    def test_with_size_roman_through_providers(self, settings: Settings) -> None:
        found = providers.search("roman", program=1, with_size=True, settings=settings)
        assert list(found[archive.SIZE_COLUMN]) == [1024, 1024]
