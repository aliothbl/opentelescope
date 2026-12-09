"""Shared fixtures.

The default suite runs without network access (FR-17): opening any socket fails, except in
tests marked ``@pytest.mark.remote``, which are excluded from the default suite (``addopts``
in pyproject).
"""

from __future__ import annotations

import socket
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pytest


class NetworkBlocked(RuntimeError):
    """An offline test tried to access the network."""


@pytest.fixture(autouse=True)
def _block_network(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[None]:
    if request.node.get_closest_marker("remote") is not None:
        yield
        return

    def guard(*args: Any, **kwargs: Any) -> Any:
        raise NetworkBlocked(
            "the default test suite does not access the network; "
            "mark the test with @pytest.mark.remote"
        )

    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(socket.socket, "connect_ex", guard)
    monkeypatch.setattr(socket, "create_connection", guard)
    monkeypatch.setattr(socket, "getaddrinfo", guard)
    yield


@pytest.fixture(autouse=True)
def _isolated_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Isolate the cache and the credential from the developer's real environment."""
    monkeypatch.delenv("MAST_API_TOKEN", raising=False)
    monkeypatch.delenv("ROMAN_EXPLORER_CACHE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path_factory.mktemp("xdg-cache")))


# --- Synthetic Roman files ---------------------------------------------------------------
#
# Small (64x64) files written with roman_datamodels ``create_fake_data``: a Gaussian source over
# noise, with quality flags at known (y, x) positions. Session-scoped: generated once and
# reused by the io, viz, convert and cli tests.

SHAPE = (64, 64)
#: (y, x) pixels flagged DO_NOT_USE in the L2 files.
DO_NOT_USE_PIXELS = ((5, 5), (20, 10))
#: (y, x) pixel flagged SATURATED only (not bad by default).
SATURATED_PIXEL = (30, 40)
#: (y, x) pixel flagged DO_NOT_USE | SATURATED.
BOTH_FLAGS_PIXEL = (40, 40)
L2_EXPOSURE_TIME = 139.8
L3_EXPOSURE_TIME = 500.0
#: (y, x) pixels with no coverage (weight 0) in the L3 file, and one non-finite pixel.
L3_NO_COVERAGE_PIXELS = ((3, 3), (60, 60))
L3_NAN_PIXEL = (50, 50)
#: gwcs bounding box tighter than the 64x64 image (outside it the WCS returns NaN).
BOUNDING_BOX = ((8.0, 55.0), (8.0, 55.0))
#: Non-square (ny, nx) image, to catch x/y swaps.
RECT_SHAPE = (48, 80)
#: wcsinfo reference used by the file without a WCS (fallback center).
NOWCS_RA_DEC = (270.0, -30.0)


def _image(seed: int, shape: tuple[int, int] = SHAPE) -> np.ndarray[Any, np.dtype[np.float32]]:
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]]
    source = 100.0 * np.exp(-((x - 32) ** 2 + (y - 32) ** 2) / (2 * 3.0**2))
    return (rng.normal(10.0, 1.0, shape) + source).astype(np.float32)


def _write_l2(
    path: Path,
    *,
    flux: str,
    with_wcs: bool = True,
    distorted: bool = False,
    bounding_box: tuple[tuple[float, float], tuple[float, float]] | None = None,
    shape: tuple[int, int] = SHAPE,
) -> Path:
    import roman_datamodels
    from roman_datamodels import datamodels
    from roman_datamodels.dqflags import pixel

    model = datamodels.ImageModel.create_fake_data(shape=shape)
    model.meta.instrument.optical_element = "F158"
    model.meta.observation.program = 1
    # cal_step is optional in the 1.2 L2 schema; when present, every step its schema lists
    # is required (the fake L2CalStep node misses some), so build it from that list.
    _, schema = roman_datamodels.get_latest_schema(
        "asdf://stsci.edu/datamodels/roman/schemas/meta/l2_cal_step"
    )
    model.meta.cal_step = {step: "INCOMPLETE" for step in schema["required"]}
    model.data = _image(seed=2, shape=shape)
    # Keep each array's schema dtype (in rdm 1.2 the L2 err is float16).
    model.err = np.ones(shape, dtype=model.err.dtype)
    dq = np.zeros(shape, dtype=np.uint32)
    for yx in DO_NOT_USE_PIXELS:
        dq[yx] = pixel.DO_NOT_USE
    dq[SATURATED_PIXEL] = pixel.SATURATED
    dq[BOTH_FLAGS_PIXEL] = pixel.DO_NOT_USE | pixel.SATURATED
    model.dq = dq
    model.meta.cal_step.flux = flux
    model.meta.exposure.exposure_time = L2_EXPOSURE_TIME
    if distorted:
        model.meta.wcs = distorted_wcs()
    if bounding_box is not None:
        model.meta.wcs.bounding_box = bounding_box
    if not with_wcs:
        model.meta.wcs = None
        model.meta.wcsinfo.ra_ref, model.meta.wcsinfo.dec_ref = NOWCS_RA_DEC
    model.save(path)
    model.close()
    return path


#: Quadratic + cubic distortion coefficient of the distorted WCS (~1 arcsec at the corners).
DISTORTION = 5e-3


def distorted_wcs() -> Any:
    """The fake-data WCS preceded by a polynomial distortion centered on the image."""
    from astropy import coordinates
    from astropy import units as u
    from astropy.modeling import models
    from gwcs import WCS
    from gwcs import coordinate_frames as cf
    from roman_datamodels import datamodels

    base = datamodels.ImageModel.create_fake_data(shape=SHAPE).meta.wcs
    c = DISTORTION
    px = models.Polynomial2D(3, c1_0=1, c2_0=c, c0_2=c / 2, c3_0=c / 100)
    py = models.Polynomial2D(3, c0_1=1, c0_2=c, c1_1=c / 2, c0_3=c / 100)
    center = (SHAPE[1] - 1) / 2
    distortion = (
        (models.Shift(-center) & models.Shift(-center))
        | models.Mapping((0, 1, 0, 1))
        | (px & py)
        | (models.Shift(center) & models.Shift(center))
    )
    detector = cf.Frame2D(name="detector", axes_names=("x", "y"), unit=(u.pix, u.pix))
    sky = cf.CelestialFrame(reference_frame=coordinates.ICRS(), name="icrs", unit=(u.deg, u.deg))
    return WCS([(detector, distortion | base.forward_transform), (sky, None)])


def _write_l3(path: Path) -> Path:
    from roman_datamodels import datamodels

    model = datamodels.MosaicModel.create_fake_data(shape=SHAPE)
    model.meta.instrument.optical_element = "F158"
    data = _image(seed=3)
    data[L3_NAN_PIXEL] = np.nan
    model.data = data
    model.err = np.ones(SHAPE, dtype=model.err.dtype)
    weight = np.ones(SHAPE, dtype=model.weight.dtype)
    for yx in L3_NO_COVERAGE_PIXELS:
        weight[yx] = 0.0
    model.weight = weight
    model.meta.coadd_info.exposure_time = L3_EXPOSURE_TIME
    model.save(path)
    model.close()
    return path


def _write_l1(path: Path) -> Path:
    from roman_datamodels import datamodels

    model = datamodels.ScienceRawModel.create_fake_data(shape=(2, 72, 72))
    model.meta.exposure.exposure_time = L2_EXPOSURE_TIME
    model.save(path)
    model.close()
    return path


def _write_flat(path: Path) -> Path:
    from roman_datamodels import datamodels

    model = datamodels.FlatRefModel.create_fake_data(shape=SHAPE)
    model.save(path)
    model.close()
    return path


def _write_catalog(path: Path) -> Path:
    from roman_datamodels import datamodels

    model = datamodels.ImageSourceCatalogModel.create_fake_data()
    model.save(path)
    model.close()
    return path


def _write_plain_asdf(path: Path) -> Path:
    import asdf

    asdf.AsdfFile({"foo": 1}).write_to(path)
    return path


@pytest.fixture(scope="session")
def roman_files(tmp_path_factory: pytest.TempPathFactory) -> Callable[[str], Path]:
    """Lazily write and cache the synthetic files by name."""
    root = tmp_path_factory.mktemp("roman")
    writers: dict[str, Callable[[Path], Path]] = {
        "l2": lambda p: _write_l2(p, flux="COMPLETE"),
        "l2_dn": lambda p: _write_l2(p, flux="INCOMPLETE"),
        "l2_nowcs": lambda p: _write_l2(p, flux="COMPLETE", with_wcs=False),
        "l2_distorted": lambda p: _write_l2(p, flux="COMPLETE", distorted=True),
        "l2_bbox": lambda p: _write_l2(p, flux="COMPLETE", bounding_box=BOUNDING_BOX),
        "l2_rect": lambda p: _write_l2(p, flux="COMPLETE", shape=RECT_SHAPE),
        "l3": _write_l3,
        "l1": _write_l1,
        "flat": _write_flat,
        "catalog": _write_catalog,
        "plain": _write_plain_asdf,
    }
    made: dict[str, Path] = {}

    def get(name: str) -> Path:
        if name not in made:
            made[name] = writers[name](root / f"{name}.asdf")
        return made[name]

    return get


@pytest.fixture(scope="session")
def l2_path(roman_files: Callable[[str], Path]) -> Path:
    """L2 image, flux-calibrated (MJy/sr), with a WCS."""
    return roman_files("l2")


@pytest.fixture(scope="session")
def l2_dn_path(roman_files: Callable[[str], Path]) -> Path:
    """L2 image before flux calibration (DN/s)."""
    return roman_files("l2_dn")


@pytest.fixture(scope="session")
def l2_nowcs_path(roman_files: Callable[[str], Path]) -> Path:
    """L2 image without a WCS; wcsinfo.ra_ref/dec_ref set to NOWCS_RA_DEC."""
    return roman_files("l2_nowcs")


@pytest.fixture(scope="session")
def l3_path(roman_files: Callable[[str], Path]) -> Path:
    """L3 mosaic with two uncovered pixels and one NaN pixel."""
    return roman_files("l3")


@pytest.fixture(scope="session")
def l1_path(roman_files: Callable[[str], Path]) -> Path:
    """L1 raw ramp (2 resultants, 72x72)."""
    return roman_files("l1")


@pytest.fixture(scope="session")
def l2_distorted_path(roman_files: Callable[[str], Path]) -> Path:
    """L2 image whose WCS has a polynomial distortion (~1 arcsec at the corners)."""
    return roman_files("l2_distorted")


@pytest.fixture(scope="session")
def l2_bbox_path(roman_files: Callable[[str], Path]) -> Path:
    """L2 image whose gwcs bounding box excludes the image border (NaN there)."""
    return roman_files("l2_bbox")


@pytest.fixture(scope="session")
def l2_rect_path(roman_files: Callable[[str], Path]) -> Path:
    """Non-square L2 image (RECT_SHAPE)."""
    return roman_files("l2_rect")
