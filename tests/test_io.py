from __future__ import annotations

import contextlib
import gc
import json
import os
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import astropy.units as u
import numpy as np
import pytest
from roman_datamodels.dqflags import pixel as dqflags

from roman_explorer import io
from roman_explorer.errors import RomanExplorerError, UnreadableFile, UnsupportedLevel

from .conftest import (
    BOTH_FLAGS_PIXEL,
    DO_NOT_USE_PIXELS,
    L2_EXPOSURE_TIME,
    L3_EXPOSURE_TIME,
    L3_NAN_PIXEL,
    L3_NO_COVERAGE_PIXELS,
    NOWCS_RA_DEC,
    SATURATED_PIXEL,
    SHAPE,
)

SATURATED = int(dqflags.SATURATED)


def _open_fds() -> int | None:
    """Number of open file descriptors (Linux only)."""
    if not sys.platform.startswith("linux"):
        return None
    return len(os.listdir("/proc/self/fd"))


def _pixels(mask: np.ndarray) -> set[tuple[int, int]]:
    """The (y, x) positions where ``mask`` is true."""
    ys, xs = np.nonzero(mask)
    return {(int(y), int(x)) for y, x in zip(ys, xs, strict=True)}


class TestOpenL2:
    def test_arrays_wcs_meta(self, l2_path: Path) -> None:
        image = io.open_image(l2_path)
        assert image.level == "L2"
        assert image.path == l2_path
        assert image.shape == SHAPE
        assert image.data.shape == image.err.shape == image.dq.shape == SHAPE
        assert image.data.dtype == np.float32
        assert image.err.dtype == np.float32
        assert image.dq.dtype == np.uint32
        assert not isinstance(image.data, np.ma.MaskedArray)
        assert image.wcs is not None
        assert image.meta["instrument"]["optical_element"] == "F158"
        assert image.meta["instrument"]["detector"] == "WFI01"
        assert "wcs" not in image.meta

    def test_raw_dq_values(self, l2_path: Path) -> None:
        dq = io.open_image(l2_path).dq
        for yx in DO_NOT_USE_PIXELS:
            assert dq[yx] == io.DO_NOT_USE
        assert dq[SATURATED_PIXEL] == SATURATED
        assert dq[BOTH_FLAGS_PIXEL] == io.DO_NOT_USE | SATURATED

    def test_arrays_are_in_memory_copies(self, l2_path: Path) -> None:
        image = io.open_image(l2_path)
        assert type(image.data) is np.ndarray
        image.data[0, 0] = -1.0  # writable: not a read-only memmap of the closed file
        assert io.open_image(l2_path).data[0, 0] != -1.0

    def test_no_file_left_open(
        self, roman_files: Callable[[str], Path], l2_path: Path, l3_path: Path, l1_path: Path
    ) -> None:
        # pyproject turns ResourceWarning / PytestUnraisableExceptionWarning into errors; the
        # descriptor count is a second check that does not rely on the warnings machinery.
        plain, catalog = roman_files("plain"), roman_files("catalog")

        def every_path() -> None:
            io.open_image(l2_path)
            io.open_image(l3_path)
            io.read_meta(l1_path)
            io.summary(l2_path)
            with pytest.raises(UnsupportedLevel):
                io.open_image(l1_path)
            with pytest.raises(UnsupportedLevel):
                io.summary(catalog)
            with pytest.raises(UnreadableFile):
                io.read_meta(plain)

        every_path()  # warm up imports and caches
        gc.collect()
        before = _open_fds()
        for _ in range(3):
            every_path()
        gc.collect()
        if before is not None:
            assert _open_fds() == before

    def test_unit_flux_calibrated(self, l2_path: Path) -> None:
        assert io.open_image(l2_path).unit == u.Unit("MJy/sr")

    def test_unit_before_flux_calibration(self, l2_dn_path: Path) -> None:
        assert io.open_image(l2_dn_path).unit == u.Unit("DN/s")

    def test_without_wcs(self, l2_nowcs_path: Path) -> None:
        assert io.open_image(l2_nowcs_path).wcs is None

    def test_accepts_str_path(self, l2_path: Path) -> None:
        assert io.open_image(str(l2_path)).path == l2_path


class TestOpenL3:
    def test_arrays_wcs_meta_unit(self, l3_path: Path) -> None:
        image = io.open_image(l3_path)
        assert image.level == "L3"
        assert image.data.shape == image.err.shape == image.dq.shape == SHAPE
        assert image.data.dtype == np.float32
        assert image.dq.dtype == np.uint32
        assert image.wcs is not None
        assert image.unit == u.Unit("MJy/sr")
        assert image.meta["instrument"]["optical_element"] == "F158"

    def test_derived_dq(self, l3_path: Path) -> None:
        dq = io.open_image(l3_path).dq
        bad = {*L3_NO_COVERAGE_PIXELS, L3_NAN_PIXEL}
        for yx in bad:
            assert dq[yx] == io.DO_NOT_USE
        assert int(np.count_nonzero(dq)) == len(bad)


class TestApplyDq:
    def test_masks_only_do_not_use_by_default(self, l2_path: Path) -> None:
        image = io.open_image(l2_path, apply_dq=True)
        assert isinstance(image.data, np.ma.MaskedArray)
        assert isinstance(image.err, np.ma.MaskedArray)
        expected = {*DO_NOT_USE_PIXELS, BOTH_FLAGS_PIXEL}
        for arr in (image.data, image.err):
            masked = _pixels(np.ma.getmaskarray(arr))
            assert masked == expected
        assert not np.ma.getmaskarray(image.data)[SATURATED_PIXEL]
        assert image.dq[SATURATED_PIXEL] == SATURATED  # raw flags still there

    def test_custom_bad_bits(self, l2_path: Path) -> None:
        image = io.open_image(l2_path, apply_dq=True, bad_bits=io.DO_NOT_USE | SATURATED)
        mask = np.ma.getmaskarray(image.data)
        assert mask[SATURATED_PIXEL]
        assert int(mask.sum()) == len(DO_NOT_USE_PIXELS) + 2

    def test_saturated_only(self, l2_path: Path) -> None:
        mask = np.ma.getmaskarray(io.open_image(l2_path, apply_dq=True, bad_bits=SATURATED).data)
        assert _pixels(mask) == {
            SATURATED_PIXEL,
            BOTH_FLAGS_PIXEL,
        }

    def test_l3(self, l3_path: Path) -> None:
        data = io.open_image(l3_path, apply_dq=True).data
        assert np.ma.getmaskarray(data)[L3_NAN_PIXEL]
        assert np.isfinite(data.compressed()).all()


class TestL1:
    def test_open_image_raises(self, l1_path: Path) -> None:
        with pytest.raises(UnsupportedLevel, match="romancal"):
            io.open_image(l1_path)

    def test_read_meta(self, l1_path: Path) -> None:
        meta = io.read_meta(l1_path)
        assert meta["instrument"]["detector"] == "WFI01"
        assert meta["exposure"]["exposure_time"] == L2_EXPOSURE_TIME

    def test_summary(self, l1_path: Path) -> None:
        s = io.summary(l1_path)
        assert s.level == "L1"
        assert s.shape == (2, 72, 72)
        assert s.unit == u.Unit("DN")
        assert s.exposure_time == L2_EXPOSURE_TIME


class TestReadMeta:
    @pytest.mark.parametrize("name", ["l1", "l2", "l3"])
    def test_json_serializable(self, name: str, request: pytest.FixtureRequest) -> None:
        meta = io.read_meta(request.getfixturevalue(f"{name}_path"))
        text = json.dumps(meta)
        assert "telescope" in meta
        assert json.loads(text) == meta

    def test_time_as_iso_string(self, l2_path: Path) -> None:
        start = io.read_meta(l2_path)["exposure"]["start_time"]
        assert isinstance(start, str)
        assert start.startswith("20")


class TestSummary:
    def test_l2_fields(self, l2_path: Path) -> None:
        s = io.summary(l2_path)
        assert (s.level, s.filter, s.detector) == ("L2", "F158", "WFI01")
        assert s.exposure_time == L2_EXPOSURE_TIME
        assert s.shape == SHAPE
        assert s.unit == u.Unit("MJy/sr")
        assert s.center_source == "wcs"

    def test_center_matches_wcs(self, l2_path: Path) -> None:
        image = io.open_image(l2_path)
        ny, nx = image.shape
        ra, dec = image.wcs((nx - 1) / 2, (ny - 1) / 2)
        center = io.summary(l2_path).center
        assert center is not None
        assert center.ra.deg == pytest.approx(ra)
        assert center.dec.deg == pytest.approx(dec)

    def test_l3_fields(self, l3_path: Path) -> None:
        s = io.summary(l3_path)
        assert (s.level, s.filter, s.detector) == ("L3", "F158", None)
        assert s.exposure_time == L3_EXPOSURE_TIME
        assert s.center is not None
        assert s.center_source == "wcs"

    def test_center_fallback_to_wcsinfo(self, l2_nowcs_path: Path) -> None:
        s = io.summary(l2_nowcs_path)
        assert s.center_source == "wcsinfo"
        assert s.center is not None
        assert (s.center.ra.deg, s.center.dec.deg) == pytest.approx(NOWCS_RA_DEC)

    def test_placeholders_become_unknown(self, l1_path: Path) -> None:
        # The L1 file has no WCS and placeholder (-999999) wcsinfo.
        s = io.summary(l1_path)
        assert s.center is None
        assert s.center_source is None
        assert "center         unknown" in str(s)

    def test_str_is_a_table(self, l2_path: Path) -> None:
        text = str(io.summary(l2_path))
        lines = text.splitlines()
        assert [line.split()[0] for line in lines] == [
            "file",
            "level",
            "filter",
            "detector",
            "exposure",
            "center",
            "shape",
            "unit",
        ]
        assert "139.8 s" in text
        assert "64 x 64" in text
        assert "from wcs" in text


class TestUnreadable:
    def test_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(UnreadableFile, match="no such file"):
            io.open_image(tmp_path / "missing.asdf")

    def test_not_asdf(self, tmp_path: Path) -> None:
        path = tmp_path / "notes.txt"
        path.write_text("hello")
        with pytest.raises(UnreadableFile, match="cannot be read as a Roman data product"):
            io.summary(path)

    def test_plain_asdf(self, tmp_path: Path) -> None:
        import asdf

        path = tmp_path / "plain.asdf"
        asdf.AsdfFile({"foo": 1}).write_to(path)
        with pytest.raises(UnreadableFile, match="cannot be read as a Roman data product"):
            io.read_meta(path)

    def test_directory(self, tmp_path: Path) -> None:
        with pytest.raises(UnreadableFile, match="not a file"):
            io.open_image(tmp_path)

    def test_is_package_error(self, tmp_path: Path) -> None:
        with pytest.raises(RomanExplorerError):
            io.open_image(tmp_path / "missing.asdf")


class TestNotAWfiImage:
    @pytest.mark.parametrize("name", ["flat", "catalog"])
    def test_open_image_and_summary_reject(
        self, name: str, roman_files: Callable[[str], Path]
    ) -> None:
        path = roman_files(name)
        for func in (io.open_image, io.summary):
            with pytest.raises(UnsupportedLevel, match="not a WFI L1/L2/L3 image") as excinfo:
                func(path)
            assert "raw ramps" not in str(excinfo.value)

    @pytest.mark.parametrize("name", ["flat", "catalog"])
    def test_read_meta_still_works(self, name: str, roman_files: Callable[[str], Path]) -> None:
        meta = io.read_meta(roman_files(name))
        json.dumps(meta)
        assert meta


def test_read_meta_without_metadata(
    roman_files: Callable[[str], Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Every roman_datamodels 1.2 product has metadata, so a stub stands in for one without.
    class NoMeta:
        pass

    @contextlib.contextmanager
    def fake_open(path: Path) -> Iterator[NoMeta]:
        yield NoMeta()

    monkeypatch.setattr(io, "_open", fake_open)
    with pytest.raises(UnsupportedLevel, match="has no metadata"):
        io.read_meta(roman_files("plain"))


def test_plain_writes_times_as_isot_whatever_their_format() -> None:
    # convert's DATE-OBS relies on this (meta.exposure.start_time, meta.coadd_info.time_first).
    from astropy.time import Time

    time = Time(58849.0, format="mjd", scale="utc")
    assert io._plain({"t": time}) == {"t": "2020-01-01T00:00:00.000"}


def test_plain_maps_non_finite_floats_to_none() -> None:
    meta = io._plain({"a": float("nan"), "b": [np.float32("inf"), 1.5], "c": np.array([np.nan])})
    assert meta == {"a": None, "b": [None, 1.5], "c": [None]}
    json.loads(json.dumps(meta, allow_nan=False))
