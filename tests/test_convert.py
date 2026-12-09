from __future__ import annotations

import shutil
import warnings
from pathlib import Path

import numpy as np
import pytest
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS, FITSFixedWarning

from roman_explorer import __version__, convert, io
from roman_explorer.errors import (
    AstrometryWarning,
    NoWcsWarning,
    OutputExists,
    RomanExplorerError,
    UnsupportedLevel,
)

from .conftest import L2_EXPOSURE_TIME, L3_EXPOSURE_TIME, RECT_SHAPE, SHAPE


def _five_points(shape: tuple[int, int]) -> tuple[np.ndarray, np.ndarray]:
    """Center and the four corners, 0-based (x, y), of an image of ``shape`` (ny, nx)."""
    ny, nx = shape
    xmax, ymax = nx - 1.0, ny - 1.0
    return (
        np.array([xmax / 2, 0.0, xmax, 0.0, xmax]),
        np.array([ymax / 2, 0.0, 0.0, ymax, ymax]),
    )


def _copy(src: Path, tmp_path: Path) -> Path:
    """Work on a private copy, so writing ``<stem>.fits`` next to it is isolated."""
    dst = tmp_path / src.name
    shutil.copy(src, dst)
    return dst


def _convert(src: Path, tmp_path: Path) -> Path:
    return convert.to_fits(_copy(src, tmp_path))


class TestStructure:
    def test_hdus_and_default_name(self, l2_path: Path, tmp_path: Path) -> None:
        src = _copy(l2_path, tmp_path)
        out = convert.to_fits(src)
        assert out == src.with_suffix(".fits")
        with fits.open(out) as hdul:
            assert [hdu.name for hdu in hdul] == ["PRIMARY", "SCI", "ERR", "DQ"]
            assert hdul[0].data is None

    def test_arrays_round_trip_exactly(self, l2_path: Path, tmp_path: Path) -> None:
        image = io.open_image(l2_path)
        with fits.open(_convert(l2_path, tmp_path)) as hdul:
            sci, err, dq = (hdul[name].data for name in ("SCI", "ERR", "DQ"))
            assert sci.dtype == np.dtype(">f4") and sci.shape == SHAPE
            np.testing.assert_array_equal(sci, image.data)
            np.testing.assert_array_equal(err, image.err)
            assert dq.dtype.kind == "u" and dq.dtype.itemsize == 4
            np.testing.assert_array_equal(dq, image.dq)

    @pytest.mark.parametrize("fixture", ["l2_path", "l2_dn_path", "l3_path", "l2_distorted_path"])
    def test_writes_without_fits_warnings(
        self, fixture: str, request: pytest.FixtureRequest, tmp_path: Path
    ) -> None:
        src = _copy(request.getfixturevalue(fixture), tmp_path)
        with warnings.catch_warnings():
            warnings.simplefilter("error", fits.verify.VerifyWarning)
            warnings.simplefilter("error", FITSFixedWarning)
            convert.to_fits(src)

    def test_opens_without_header_warnings(self, l2_distorted_path: Path, tmp_path: Path) -> None:
        out = _convert(l2_distorted_path, tmp_path)
        with warnings.catch_warnings():
            warnings.simplefilter("error", FITSFixedWarning)
            warnings.simplefilter("error", fits.verify.VerifyWarning)
            with fits.open(out) as hdul:
                hdul.verify("exception")
                for name in ("SCI", "ERR", "DQ"):
                    assert WCS(hdul[name].header).has_celestial


class TestHeaders:
    def test_l2_metadata(self, l2_path: Path, tmp_path: Path) -> None:
        with fits.open(_convert(l2_path, tmp_path)) as hdul:
            primary = hdul[0].header
            assert primary["FILTER"] == "F158"
            assert primary["DETECTOR"] == "WFI01"
            assert primary["EXPTIME"] == L2_EXPOSURE_TIME
            assert primary["PROGRAM"] == 1
            assert primary["DATE-OBS"].startswith("2020-01-01T")
            assert primary["LEVEL"] == "L2"
            assert primary["ORIGIN"] == "roman-explorer"
            assert primary["RE_VER"] == __version__
            assert hdul["DQ"].header["DQSOURCE"] == "pipeline"

    def test_l3_metadata(self, l3_path: Path, tmp_path: Path) -> None:
        with fits.open(_convert(l3_path, tmp_path)) as hdul:
            primary = hdul[0].header
            assert primary["LEVEL"] == "L3"
            assert primary["FILTER"] == "F158"
            assert primary["EXPTIME"] == L3_EXPOSURE_TIME
            assert "DETECTOR" not in primary
            # The fake data leaves the L3 program as a placeholder: omitted, not -999999.
            assert "PROGRAM" not in primary
            # DATE-OBS comes from meta.coadd_info.time_first.
            assert primary["DATE-OBS"].startswith("2020-01-01T")
            assert hdul["DQ"].header["DQSOURCE"] == "derived"
            np.testing.assert_array_equal(hdul["DQ"].data, io.open_image(l3_path).dq)

    @pytest.mark.parametrize(
        ("fixture", "bunit"),
        [("l2_path", "MJy sr-1"), ("l2_dn_path", "DN/s"), ("l3_path", "MJy sr-1")],
    )
    def test_bunit(
        self, fixture: str, bunit: str, request: pytest.FixtureRequest, tmp_path: Path
    ) -> None:
        with fits.open(_convert(request.getfixturevalue(fixture), tmp_path)) as hdul:
            assert hdul["SCI"].header["BUNIT"] == bunit
            assert hdul["ERR"].header["BUNIT"] == bunit
            assert "BUNIT" not in hdul["DQ"].header


class TestAstrometry:
    @pytest.mark.parametrize("fixture", ["l2_path", "l2_distorted_path", "l3_path", "l2_rect_path"])
    def test_wcserrmx_and_five_points(
        self, fixture: str, request: pytest.FixtureRequest, tmp_path: Path
    ) -> None:
        src = request.getfixturevalue(fixture)
        image = io.open_image(src)
        with fits.open(_convert(src, tmp_path)) as hdul:
            header = hdul["SCI"].header
            errmax = header["WCSERRMX"]
            assert isinstance(errmax, float)
            assert 0 < errmax < convert.SIP_ERROR_WARN_ARCSEC  # tiny, but not rounded to 0
            fits_wcs = WCS(header)
        points = _five_points(image.shape)
        ra, dec = image.wcs(*points)
        approx = fits_wcs.pixel_to_world(*points)
        sep = SkyCoord(ra, dec, unit="deg").separation(approx).arcsec
        # Relative tolerance: WCSERRMX keeps 6 significant digits.
        assert np.all(sep <= errmax * (1 + 1e-5))

    def test_sip_really_models_the_distortion(
        self, l2_distorted_path: Path, tmp_path: Path
    ) -> None:
        image = io.open_image(l2_distorted_path)
        with fits.open(_convert(l2_distorted_path, tmp_path)) as hdul:
            header = hdul["SCI"].header
        assert header["CTYPE1"] == "RA---TAN-SIP"
        assert header["A_ORDER"] >= 2
        tan_only = header.copy()
        for key in list(tan_only.keys()):
            if key.startswith(("A_", "B_", "AP_", "BP_")):
                del tan_only[key]
        tan_only["CTYPE1"], tan_only["CTYPE2"] = "RA---TAN", "DEC--TAN"
        without_sip = convert.sip_error_arcsec(image.wcs, tan_only, image.shape)
        assert without_sip > 0.5  # the distortion is ~1 arcsec at the corners
        assert header["WCSERRMX"] < without_sip / 100

    def test_sip_error_grid_includes_edges(self, l2_path: Path) -> None:
        image = io.open_image(l2_path)
        header = image.wcs.to_fits_sip(bounding_box=((0, 63), (0, 63)))
        shifted = header.copy()
        shifted["CRVAL1"] += 1 / 3600  # 1 arcsec in RA everywhere
        error = convert.sip_error_arcsec(image.wcs, shifted, image.shape)
        assert 0.5 < error < 1.0  # 1 arcsec in RA at dec ~45 deg is ~0.71 arcsec on sky

    def test_large_error_warns(
        self, l2_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(convert, "sip_error_arcsec", lambda *a, **k: 0.5)
        with pytest.warns(AstrometryWarning, match="0.5 arcsec"):
            out = _convert(l2_path, tmp_path)
        with fits.open(out) as hdul:
            assert hdul["SCI"].header["WCSERRMX"] == 0.5

    def test_fit_failure_writes_without_astrometry(
        self, l2_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from gwcs import WCS as GWCS

        def boom(*args: object, **kwargs: object) -> None:
            raise ValueError("did not converge")

        monkeypatch.setattr(GWCS, "to_fits_sip", boom)
        with pytest.warns(AstrometryWarning, match="did not converge"):
            out = _convert(l2_path, tmp_path)
        with fits.open(out) as hdul:
            assert "CTYPE1" not in hdul["SCI"].header
            assert "WCSERRMX" not in hdul["SCI"].header


class TestNoWcs:
    def test_warns_and_writes_without_astrometry(self, l2_nowcs_path: Path, tmp_path: Path) -> None:
        with pytest.warns(NoWcsWarning, match="no WCS"):
            out = _convert(l2_nowcs_path, tmp_path)
        with fits.open(out) as hdul:
            for name in ("SCI", "ERR", "DQ"):
                assert "CTYPE1" not in hdul[name].header
            assert "WCSERRMX" not in hdul["SCI"].header
            assert hdul["SCI"].header["BUNIT"] == "MJy sr-1"


class TestOutput:
    def test_existing_output_is_not_overwritten(self, l2_path: Path, tmp_path: Path) -> None:
        src = _copy(l2_path, tmp_path)
        out = convert.to_fits(src)
        before = out.read_bytes()
        with pytest.raises(OutputExists, match="already exists"):
            convert.to_fits(src)
        assert out.read_bytes() == before

    def test_overwrite(self, l2_path: Path, tmp_path: Path) -> None:
        src = _copy(l2_path, tmp_path)
        convert.to_fits(src)
        assert convert.to_fits(src, overwrite=True) == src.with_suffix(".fits")

    def test_explicit_file_and_directory(self, l2_path: Path, tmp_path: Path) -> None:
        named = convert.to_fits(l2_path, tmp_path / "sub" / "x.fits")
        assert named == tmp_path / "sub" / "x.fits" and named.is_file()
        into_dir = convert.to_fits(l2_path, tmp_path)
        assert into_dir == tmp_path / "l2.fits" and into_dir.is_file()

    def test_output_exists_is_package_error(self, l2_path: Path, tmp_path: Path) -> None:
        convert.to_fits(l2_path, tmp_path / "a.fits")
        with pytest.raises(RomanExplorerError):
            convert.to_fits(l2_path, tmp_path / "a.fits")

    def test_existing_file_given_as_directory(self, l2_path: Path, tmp_path: Path) -> None:
        (tmp_path / "somefile").write_text("x")
        with pytest.raises(OutputExists, match="is a file, not a directory"):
            convert.to_fits(l2_path, f"{tmp_path / 'somefile'}/")

    def test_l1_is_rejected(self, l1_path: Path, tmp_path: Path) -> None:
        with pytest.raises(UnsupportedLevel):
            convert.to_fits(l1_path, tmp_path / "l1.fits")
        assert not (tmp_path / "l1.fits").exists()


class TestEdgeCases:
    def test_bounding_box_nan_is_ignored(self, l2_bbox_path: Path, tmp_path: Path) -> None:
        image = io.open_image(l2_bbox_path)
        ra, _ = image.wcs(0.0, 0.0)
        assert np.isnan(ra)  # the corner is outside the gwcs bounding box
        with fits.open(_convert(l2_bbox_path, tmp_path)) as hdul:
            errmax = hdul["SCI"].header["WCSERRMX"]
        assert np.isfinite(errmax) and errmax < convert.SIP_ERROR_WARN_ARCSEC

    def test_unmeasurable_error_warns_without_keyword(
        self, l2_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(convert, "sip_error_arcsec", lambda *a, **k: float("nan"))
        with pytest.warns(AstrometryWarning, match="could not be measured"):
            out = _convert(l2_path, tmp_path)
        with fits.open(out) as hdul:
            assert "WCSERRMX" not in hdul["SCI"].header
            assert hdul["SCI"].header["CTYPE1"].startswith("RA---TAN")

    def test_new_directory_with_trailing_slash(self, l2_path: Path, tmp_path: Path) -> None:
        out = convert.to_fits(l2_path, f"{tmp_path / 'newdir'}/")
        assert out == tmp_path / "newdir" / "l2.fits" and out.is_file()

    def test_refuses_to_overwrite_the_input(self, l2_path: Path, tmp_path: Path) -> None:
        src = _copy(l2_path, tmp_path)
        before = src.read_bytes()
        with pytest.raises(OutputExists, match="is the input file"):
            convert.to_fits(src, src, overwrite=True)
        assert src.read_bytes() == before

    def test_non_square_arrays(self, l2_rect_path: Path, tmp_path: Path) -> None:
        with fits.open(_convert(l2_rect_path, tmp_path)) as hdul:
            assert hdul["SCI"].data.shape == RECT_SHAPE
            assert hdul["SCI"].header["NAXIS1"] == RECT_SHAPE[1]
            assert hdul["SCI"].header["NAXIS2"] == RECT_SHAPE[0]

    def test_write_is_atomic(
        self, l2_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = tmp_path / "x.fits"

        def broken(self: fits.HDUList, name: object, **kwargs: object) -> None:
            Path(str(name)).write_bytes(b"partial")
            raise OSError("disk full")

        monkeypatch.setattr(fits.HDUList, "writeto", broken)
        with pytest.raises(OSError, match="disk full"):
            convert.to_fits(l2_path, target)
        assert not target.exists()
        assert list(tmp_path.iterdir()) == []

    def test_no_part_file_left(self, l2_path: Path, tmp_path: Path) -> None:
        convert.to_fits(l2_path, tmp_path / "y.fits")
        assert [p.name for p in tmp_path.iterdir()] == ["y.fits"]


class TestAxisOrder:
    """x is the second array axis (nx) and y the first (ny): a swap must fail here."""

    def test_sip_fit_bounding_box(
        self, l2_rect_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from gwcs import WCS as GWCS

        original = GWCS.to_fits_sip
        seen: list[object] = []

        def spy(self: GWCS, *args: object, **kwargs: object) -> fits.Header:
            seen.append(kwargs.get("bounding_box"))
            return original(self, *args, **kwargs)

        monkeypatch.setattr(GWCS, "to_fits_sip", spy)
        _convert(l2_rect_path, tmp_path)
        ny, nx = RECT_SHAPE
        assert seen == [((0, nx - 1), (0, ny - 1))]

    def test_error_grid_spans_x_then_y(self, l2_rect_path: Path) -> None:
        image = io.open_image(l2_rect_path)
        ny, nx = RECT_SHAPE
        header = image.wcs.to_fits_sip(bounding_box=((0, nx - 1), (0, ny - 1)))
        seen: dict[str, float] = {}

        def recording_wcs(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
            seen["xmax"], seen["ymax"] = float(x.max()), float(y.max())
            return image.wcs(x, y)  # type: ignore[no-any-return]

        convert.sip_error_arcsec(recording_wcs, header, image.shape)
        assert seen == {"xmax": nx - 1, "ymax": ny - 1}

    def test_fits_wcs_center_matches_gwcs_center(self, l2_rect_path: Path, tmp_path: Path) -> None:
        image = io.open_image(l2_rect_path)
        ny, nx = image.shape
        with fits.open(_convert(l2_rect_path, tmp_path)) as hdul:
            header = hdul["SCI"].header
        # FITS CRPIX is 1-based: the fit is centered on the image center.
        assert header["CRPIX1"] == pytest.approx((nx - 1) / 2 + 1)
        assert header["CRPIX2"] == pytest.approx((ny - 1) / 2 + 1)


class TestErrorMeasurement:
    def test_fits_side_nan_is_not_hidden(
        self, l2_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        image = io.open_image(l2_path)
        header = image.wcs.to_fits_sip(bounding_box=((0, 63), (0, 63)))
        real = convert.WCS

        class HoleyWcs:
            def __init__(self, hdr: fits.Header) -> None:
                self._wcs = real(hdr)

            def pixel_to_world(self, x: np.ndarray, y: np.ndarray) -> SkyCoord:
                world = self._wcs.pixel_to_world(x, y)
                ra = world.ra.deg.copy()
                ra.flat[0] = np.nan
                return SkyCoord(ra, world.dec.deg, unit="deg")

        monkeypatch.setattr(convert, "WCS", HoleyWcs)
        assert np.isnan(convert.sip_error_arcsec(image.wcs, header, image.shape))
