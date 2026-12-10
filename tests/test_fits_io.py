"""JWST and Hubble FITS images through io.open_image / summary and viz.save_png."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits
from astropy.wcs import WCS

from roman_explorer import io, viz
from roman_explorer.convert import to_fits
from roman_explorer.errors import UnreadableFile, UnsupportedLevel

SHAPE = (64, 80)


def _wcs() -> WCS:
    w = WCS(naxis=2)
    w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    w.wcs.crval = [274.7, -13.8]
    w.wcs.crpix = [40.5, 32.5]
    w.wcs.cdelt = [-0.031 / 3600, 0.031 / 3600]
    return w


def _write(path: Path, *, telescope: str, dq: bool, weight: bool, **primary: object) -> Path:
    rng = np.random.default_rng(1)
    data = rng.normal(1.0, 0.1, SHAPE).astype(np.float32)
    data[0, 0] = np.nan
    head = fits.Header()
    head["TELESCOP"] = telescope
    for key, value in primary.items():
        head[key] = value
    sci_header = _wcs().to_header()
    sci_header["BUNIT"] = "MJy/sr"
    hdus = [
        fits.PrimaryHDU(header=head),
        fits.ImageHDU(data, header=sci_header, name="SCI"),
        fits.ImageHDU(np.full(SHAPE, 0.1, np.float32), name="ERR"),
    ]
    if dq:
        flags = np.zeros(SHAPE, np.uint32)
        flags[1, 1] = 1
        hdus.append(fits.ImageHDU(flags, name="DQ"))
    if weight:
        wht = np.ones(SHAPE, np.float32)
        wht[2, 2] = 0
        hdus.append(fits.ImageHDU(wht, name="WHT"))
    fits.HDUList(hdus).writeto(path)
    return path


@pytest.fixture
def jwst_cal(tmp_path: Path) -> Path:
    return _write(
        tmp_path / "jw01345001001_02101_00001_nrca1_cal.fits",
        telescope="JWST",
        dq=True,
        weight=False,
        FILTER="F200W",
        DETECTOR="NRCA1",
        EFFEXPTM=300.0,
    )


@pytest.fixture
def jwst_i2d(tmp_path: Path) -> Path:
    return _write(
        tmp_path / "jw01345-o001_t021_nircam_clear-f200w_i2d.fits",
        telescope="JWST",
        dq=False,
        weight=True,
        FILTER="F200W",
    )


@pytest.fixture
def hst_drz(tmp_path: Path) -> Path:
    return _write(
        tmp_path / "jbtaa0010_drz.fits",
        telescope="HST",
        dq=False,
        weight=True,
        FILTER1="CLEAR1L",
        FILTER2="F606W",
        EXPTIME=500.0,
    )


def test_open_jwst_cal(jwst_cal: Path) -> None:
    image = io.open_image(jwst_cal, apply_dq=True)
    assert image.level == "L2"
    assert image.shape == SHAPE
    assert image.meta["mission"] == "JWST"
    assert image.unit.to_string() == "MJy / sr"
    assert image.data.mask[1, 1] and image.data.mask[0, 0]
    assert not image.data.mask[5, 5]
    assert image.wcs is not None


def test_open_combined_derives_dq_from_weight(jwst_i2d: Path, hst_drz: Path) -> None:
    for path in (jwst_i2d, hst_drz):
        image = io.open_image(path)
        assert image.level == "L3"
        assert image.dq[2, 2] == 1 and image.dq[0, 0] == 1 and image.dq[5, 5] == 0


def test_summary(jwst_cal: Path, hst_drz: Path) -> None:
    s = io.summary(jwst_cal)
    assert (s.level, s.filter, s.detector, s.exposure_time) == ("L2", "F200W", "NRCA1", 300.0)
    assert s.center is not None and s.center_source == "wcs"
    assert s.center.ra.deg == pytest.approx(274.7, abs=1e-3)
    assert "F200W" in str(s)
    h = io.summary(hst_drz)
    assert (h.level, h.filter, h.exposure_time) == ("L3", "F606W", 500.0)


def test_read_meta(jwst_cal: Path) -> None:
    meta = io.read_meta(jwst_cal)
    assert meta["primary"]["FILTER"] == "F200W"


def test_save_png(jwst_i2d: Path, tmp_path: Path) -> None:
    out = viz.save_png(io.open_image(jwst_i2d), tmp_path / "p.png", size=64)
    assert out.is_file() and out.stat().st_size > 0


def test_preview_with_axes(jwst_cal: Path) -> None:
    figure = viz.preview(io.open_image(jwst_cal))
    assert figure is not None


def test_raw_and_bad_files(tmp_path: Path) -> None:
    raw = _write(tmp_path / "jbtaa0010_raw.fits", telescope="HST", dq=True, weight=False)
    with pytest.raises(UnsupportedLevel, match="raw"):
        io.open_image(raw)
    assert io.summary(raw).level == "L1"
    bad = tmp_path / "broken.fits"
    bad.write_text("not fits")
    with pytest.raises(UnreadableFile):
        io.open_image(bad)


def test_to_fits_refuses_fits(jwst_cal: Path) -> None:
    with pytest.raises(UnsupportedLevel, match="already a FITS"):
        to_fits(jwst_cal)
