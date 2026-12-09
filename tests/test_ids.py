from __future__ import annotations

from typing import Any, ClassVar

import pytest

from roman_explorer.errors import InvalidDatasetId, RomanExplorerError
from roman_explorer.ids import WFI_FILTERS, DatasetId, parse_id

# Example ID from the project intake.
INTAKE_ID = "r0000101001001001001_0002_wfi01_f158"


class TestValid:
    def test_intake_id_slicing(self) -> None:
        d = parse_id(INTAKE_ID)
        assert (d.program, d.plan, d.pass_, d.segment, d.observation, d.visit) == (
            1,
            1,
            1,
            1,
            1,
            1,
        )
        assert d.exposure == 2
        assert d.detector == "wfi01"
        assert d.detector_num == 1
        assert d.filter == "f158"
        assert d.visit_id == "0000101001001001001"
        assert d.raw == INTAKE_ID

    def test_distinct_digits_land_in_the_right_fields(self) -> None:
        d = parse_id("r0100402003004005006_0789_wfi18_f213")
        assert (d.program, d.plan, d.pass_, d.segment, d.observation, d.visit) == (
            1004,
            2,
            3,
            4,
            5,
            6,
        )
        assert (d.exposure, d.detector_num, d.filter) == (789, 18, "f213")

    @pytest.mark.parametrize(
        "dataset_id",
        [INTAKE_ID, "r0100402003004005006_0789_wfi18_f213", "r9999999999999999999_9999_wfi10_f062"],
    )
    def test_round_trip(self, dataset_id: str) -> None:
        assert str(parse_id(dataset_id)) == dataset_id

    def test_case_and_whitespace_are_normalized(self) -> None:
        d = parse_id("  R0000101001001001001_0002_WFI01_F158\n")
        assert str(d) == INTAKE_ID
        assert d.raw == "R0000101001001001001_0002_WFI01_F158"
        assert d == parse_id(INTAKE_ID)

    @pytest.mark.parametrize("filter_", sorted(WFI_FILTERS))
    def test_every_wfi_filter(self, filter_: str) -> None:
        assert parse_id(f"r0000101001001001001_0002_wfi01_{filter_}").filter == filter_

    def test_frozen(self) -> None:
        d = parse_id(INTAKE_ID)
        with pytest.raises(AttributeError):
            d.program = 2  # type: ignore[misc]


def _bad(dataset_id: str, component: str, fragment: str) -> object:
    return pytest.param(dataset_id, component, fragment, id=f"{component}:{dataset_id}")


@pytest.mark.parametrize(
    ("dataset_id", "component", "fragment"),
    [
        _bad("", "prefix", "''"),
        _bad("nope", "prefix", "'n'"),
        _bad("x0000101001001001001_0002_wfi01_f158", "prefix", "'x'"),
        _bad("r000010100100100100_0002_wfi01_f158", "visit_id", "18 characters"),
        _bad("r000010100100100100100_0002_wfi01_f158", "visit_id", "21 characters"),
        _bad("r00a0101001001001001_0002_wfi01_f158", "program", "'00a01'"),
        _bad("r00001x1001001001001_0002_wfi01_f158", "plan", "'x1'"),
        _bad("r00001010x1001001001_0002_wfi01_f158", "pass", "'0x1'"),
        _bad("r00001010010x1001001_0002_wfi01_f158", "segment", "'0x1'"),
        _bad("r00001010010010x1001_0002_wfi01_f158", "observation", "'0x1'"),
        _bad("r0000101001001001x01_0002_wfi01_f158", "visit", "'x01'"),
        _bad("r0000101001001001001-0002_wfi01_f158", "visit_id", "24 characters"),
        _bad("r0000101001001001001__0002_wfi01_f158", "exposure", "''"),
        _bad("r0000101001001001001_002_wfi01_f158", "exposure", "'002'"),
        _bad("r0000101001001001001_00a2_wfi01_f158", "exposure", "'00a2'"),
        _bad("r0000101001001001001_0002_wfi00_f158", "detector", "'wfi00'"),
        _bad("r0000101001001001001_0002_wfi19_f158", "detector", "'wfi19'"),
        _bad("r0000101001001001001_0002_wfi1_f158", "detector", "'wfi1'"),
        _bad("r0000101001001001001_0002_nrc01_f158", "detector", "'nrc01'"),
        _bad("r0000101001001001001_0002_wfi01_f999", "filter", "'f999'"),
        _bad("r0000101001001001001_0002_wfi01_grism", "filter", "'grism'"),
        _bad("r0000101001001001001_0002_wfi01_f158_cal", "suffix", "'cal'"),
        _bad("r0000101001001001001_0002_wfi01_f158_cal.asdf", "suffix", "not a file name"),
        _bad("r0000101001001001001_0002_wfi01_f158.asdf", "suffix", "'.asdf'"),
        _bad("r0000101001001001001_0002_wfi01", "filter", "''"),
        _bad("r0000101001001001001", "exposure", "''"),
    ],
)
def test_invalid_ids_name_the_component(dataset_id: str, component: str, fragment: str) -> None:
    with pytest.raises(InvalidDatasetId) as excinfo:
        parse_id(dataset_id)
    err = excinfo.value
    assert err.component == component
    message = str(err)
    assert f"{component}: expected " in message
    assert fragment in message


def test_invalid_id_is_a_package_and_value_error() -> None:
    with pytest.raises(RomanExplorerError):
        parse_id("nope")
    with pytest.raises(ValueError):
        parse_id("nope")


def test_visit_id_length_message_is_plain_language() -> None:
    with pytest.raises(InvalidDatasetId, match=r"visit_id: expected 19 digits \(program 5 \+"):
        parse_id("r00001_0002_wfi01_f158")


class TestDirectConstruction:
    FIELDS: ClassVar[dict[str, Any]] = {
        "program": 1,
        "plan": 1,
        "pass_": 1,
        "segment": 1,
        "observation": 1,
        "visit": 1,
        "exposure": 2,
        "detector": "wfi01",
        "filter": "f158",
    }

    def test_valid_construction_equals_parsed(self) -> None:
        assert DatasetId(**self.FIELDS) == parse_id(INTAKE_ID)

    @pytest.mark.parametrize(
        ("override", "component"),
        [
            ({"program": 100_000}, "program"),
            ({"plan": -1}, "plan"),
            ({"exposure": 10_000}, "exposure"),
            ({"detector": "wfi7"}, "detector"),
            ({"filter": "F158"}, "filter"),
        ],
    )
    def test_invalid_construction_is_rejected(
        self, override: dict[str, Any], component: str
    ) -> None:
        with pytest.raises(InvalidDatasetId) as excinfo:
            DatasetId(**{**self.FIELDS, **override})
        assert excinfo.value.component == component


class TestIntegration:
    def test_usable_as_dict_key(self) -> None:
        cache: dict[DatasetId, str] = {parse_id(INTAKE_ID): "a.asdf"}
        assert cache[parse_id(INTAKE_ID.upper())] == "a.asdf"

    def test_group_by_filter_and_sort(self) -> None:
        ids = [
            parse_id("r0000101001001001002_0001_wfi02_f158"),
            parse_id("r0000101001001001001_0002_wfi01_f213"),
            parse_id("r0000101001001001001_0001_wfi03_f062"),
            parse_id("r0000101001001001001_0003_wfi01_f062"),
        ]
        ordered = sorted(ids, key=lambda d: d.group_key)
        assert [str(d) for d in ordered] == [
            "r0000101001001001001_0001_wfi03_f062",
            "r0000101001001001001_0003_wfi01_f062",
            "r0000101001001001001_0002_wfi01_f213",
            "r0000101001001001002_0001_wfi02_f158",
        ]
        groups: dict[tuple[int, int, int, int, int, int, str], list[DatasetId]] = {}
        for d in ids:
            groups.setdefault(d.group_key, []).append(d)
        assert len(groups) == 3
        assert {d.filter for d in groups[ordered[0].group_key]} == {"f062"}
