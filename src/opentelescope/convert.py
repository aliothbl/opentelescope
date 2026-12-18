"""Convert Roman L2/L3 ASDF files to FITS (FR-11, FR-12).

The output has four HDUs:

* ``PRIMARY``: no data; metadata ``FILTER``, ``DETECTOR``, ``EXPTIME``, ``PROGRAM``,
  ``DATE-OBS``, ``LEVEL``, ``ORIGIN`` and ``OT_VER`` (keywords whose value is unknown in the
  file are left out).
* ``SCI`` and ``ERR``: float32 image and uncertainty, with ``BUNIT`` and the WCS.
* ``DQ``: uint32 quality flags, with the WCS. In L3 the flags are derived by
  :func:`opentelescope.io.open_image` (``DQSOURCE = 'derived'``).

The Roman WCS is a ``gwcs`` object, which DS9 cannot read; it is approximated by a FITS
TAN-SIP WCS (``gwcs.WCS.to_fits_sip``). The largest separation between the two on a grid
that includes the image edges is written to the ``SCI`` header as ``WCSERRMX`` (arcsec).
"""

from __future__ import annotations

import logging
import math
import os
import warnings
from pathlib import Path
from typing import Any

import astropy.units as u
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS

from . import __version__
from ._fits import is_fits
from ._meta import meta_number, meta_text
from .errors import AstrometryWarning, NoWcsWarning, OutputExists, UnsupportedLevel
from .io import TelescopeImage, open_image

__all__ = ["SIP_ERROR_WARN_ARCSEC", "sip_error_arcsec", "to_fits"]

logger = logging.getLogger(__name__)

#: Above this approximation error (arcsec), :func:`to_fits` warns.
SIP_ERROR_WARN_ARCSEC = 0.1
_ERROR_GRID = 64
# Keywords of the to_fits_sip header that describe the data, not the WCS.
_NOT_WCS = ("NAXIS", "NAXIS1", "NAXIS2")


def to_fits(
    path: Path | str,
    out: Path | str | None = None,
    *,
    overwrite: bool = False,
    max_pix_error: float = 0.1,
) -> Path:
    """Write an L2 or L3 Roman file as FITS and return the output path.

    Args:
        path: the ASDF file.
        out: output file, or a directory (existing, or given with a trailing ``/``);
            default ``<stem>.fits`` next to ``path``.
        overwrite: replace an existing output file.
        max_pix_error: target accuracy of the SIP fit, in pixels.

    Raises:
        OutputExists: the output exists and ``overwrite`` is false, or it is the input
            file itself.
        UnreadableFile, UnsupportedLevel: see :func:`opentelescope.io.open_image`.

    Warns:
        NoWcsWarning: the file has no WCS (the FITS has no astrometry).
        AstrometryWarning: the SIP approximation error exceeds ``SIP_ERROR_WARN_ARCSEC``,
            or it cannot be measured (the WCS is undefined on the whole grid).

    The file is written to ``<out>.part`` and renamed, so an interrupted run never leaves
    a truncated FITS under the final name.
    """
    path = Path(path)
    if is_fits(path):
        raise UnsupportedLevel(
            f"{path.name} is already a FITS file (JWST/Hubble products are FITS): "
            "open it directly in DS9, Aladin or astropy"
        )
    target = _output_path(path, out)
    if target.resolve() == path.resolve():
        raise OutputExists(f"{target} is the input file; choose another output")
    if target.exists() and not overwrite:
        raise OutputExists(f"{target} already exists; use overwrite=True (--overwrite)")

    image = open_image(path)
    wcs_header = _wcs_header(image, max_pix_error)
    bunit = _fits_unit(image.unit)

    sci = fits.ImageHDU(np.asarray(image.data, dtype=np.float32), name="SCI")
    err = fits.ImageHDU(np.asarray(image.err, dtype=np.float32), name="ERR")
    dq = fits.ImageHDU(np.asarray(image.dq, dtype=np.uint32), name="DQ")
    for hdu in (sci, err, dq):
        if wcs_header is not None:
            hdu.header.extend(wcs_header, update=True)
    for hdu in (sci, err):
        hdu.header["BUNIT"] = (bunit, "physical unit of the array")
    dq.header["DQSOURCE"] = (
        "derived" if image.level == "L3" else "pipeline",
        "DO_NOT_USE: weight<=0 or non-finite" if image.level == "L3" else "Roman dq array",
    )

    if wcs_header is not None:
        error = sip_error_arcsec(image.wcs, wcs_header, image.shape)
        if not np.isfinite(error):
            warnings.warn(
                f"{path.name}: the astrometry error could not be measured (the original "
                "WCS is undefined on the whole grid, or the FITS WCS is undefined at points "
                "where the original WCS is defined); WCSERRMX is not written",
                AstrometryWarning,
                stacklevel=2,
            )
        else:
            sci.header["WCSERRMX"] = (
                float(f"{error:.6g}"),
                "[arcsec] max SIP vs gwcs separation on the grid",
            )
            logger.info("%s: SIP astrometry max error %.4g arcsec", path.name, error)
        if np.isfinite(error) and error > SIP_ERROR_WARN_ARCSEC:
            warnings.warn(
                f"{path.name}: the FITS astrometry differs from the original WCS by up to "
                f"{error:.3g} arcsec (threshold {SIP_ERROR_WARN_ARCSEC} arcsec)",
                AstrometryWarning,
                stacklevel=2,
            )

    hdul = fits.HDUList([fits.PrimaryHDU(header=_primary_header(image)), sci, err, dq])
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    try:
        hdul.writeto(partial, overwrite=True, output_verify="exception")
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
    return target


def sip_error_arcsec(
    gwcs_obj: Any, header: fits.Header, shape: tuple[int, int], *, n: int = _ERROR_GRID
) -> float:
    """Largest separation (arcsec) between ``gwcs_obj`` and the FITS WCS in ``header``.

    Evaluated on an ``n`` x ``n`` grid of 0-based pixel positions that includes the edges
    of an image of ``shape`` (ny, nx). Grid points where the gwcs is undefined (NaN, e.g.
    outside its bounding box) are ignored. Returns ``nan`` if the gwcs is undefined on the
    whole grid, or if the FITS WCS is undefined at a point where the gwcs is defined (a
    broken approximation must not look accurate).
    """
    ny, nx = shape
    x, y = np.meshgrid(np.linspace(0, nx - 1, n), np.linspace(0, ny - 1, n))
    ra, dec = gwcs_obj(x, y)
    original = SkyCoord(ra * u.deg, dec * u.deg, frame="icrs")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", fits.verify.VerifyWarning)
        approx = WCS(header).pixel_to_world(x, y)
    defined = np.isfinite(ra) & np.isfinite(dec)
    separation = np.asarray(original.separation(approx).arcsec)[defined]
    if separation.size == 0 or not np.all(np.isfinite(separation)):
        return math.nan
    return float(separation.max())


def _output_path(path: Path, out: Path | str | None) -> Path:
    if out is None:
        return path.with_suffix(".fits")
    target = Path(out)
    names_a_directory = str(out).endswith(("/", os.sep))
    if names_a_directory and target.exists() and not target.is_dir():
        raise OutputExists(f"{target} is a file, not a directory")
    if target.is_dir() or names_a_directory:
        return target / f"{path.stem}.fits"
    return target


def _wcs_header(image: TelescopeImage, max_pix_error: float) -> fits.Header | None:
    """The TAN-SIP header approximating the image's gwcs, or ``None`` without a WCS."""
    if image.wcs is None:
        warnings.warn(
            f"{image.path.name} has no WCS: the FITS file has no astrometry",
            NoWcsWarning,
            stacklevel=3,
        )
        return None
    ny, nx = image.shape
    try:
        header: fits.Header = image.wcs.to_fits_sip(
            bounding_box=((0, nx - 1), (0, ny - 1)), max_pix_error=max_pix_error, degree=None
        )
    except (ValueError, RuntimeError, np.linalg.LinAlgError) as exc:  # fit did not converge
        warnings.warn(
            f"{image.path.name}: the WCS could not be approximated as FITS SIP "
            f"({type(exc).__name__}: {exc}); the FITS file has no astrometry",
            AstrometryWarning,
            stacklevel=3,
        )
        return None
    for key in _NOT_WCS:
        header.remove(key, ignore_missing=True)
    return header


def _fits_unit(unit: u.UnitBase) -> str:
    """The unit as a FITS ``BUNIT`` string (``DN/s`` is not FITS-standard but customary)."""
    try:
        return str(unit.to_string("fits"))
    except ValueError:
        return str(unit.to_string("generic")).replace(" ", "")


def _primary_header(image: TelescopeImage) -> fits.Header:
    meta = image.meta
    instrument = meta.get("instrument", {})
    filter_ = meta_text(instrument.get("optical_element"))
    program = meta_number(meta.get("observation", {}).get("program"))
    if image.level == "L3":
        # roman_datamodels 1.2 mosaics: exposure time and dates live in meta.coadd_info.
        coadd_info = meta.get("coadd_info", {})
        detector = None
        exptime = meta_number(coadd_info.get("exposure_time"))
        date_obs = meta_text(coadd_info.get("time_first"))
    else:
        detector = meta_text(instrument.get("detector"))
        exptime = meta_number(meta.get("exposure", {}).get("exposure_time"))
        date_obs = meta_text(meta.get("exposure", {}).get("start_time"))

    header = fits.Header()
    cards: list[tuple[str, Any, str]] = [
        ("TELESCOP", "ROMAN", "telescope"),
        ("INSTRUME", "WFI", "instrument"),
        ("LEVEL", image.level, "Roman product level"),
        ("FILTER", filter_, "optical element"),
        ("DETECTOR", detector, "WFI detector"),
        ("EXPTIME", exptime, "[s] exposure time"),
        ("PROGRAM", None if program is None else int(program), "Roman program"),
        ("DATE-OBS", date_obs, "observation start (UTC)"),
        ("ORIGIN", "opentelescope", "file written by"),
        ("OT_VER", __version__, "opentelescope version"),
        ("FILENAME", image.path.name, "source ASDF file"),
    ]
    for key, value, comment in cards:
        if value is not None:
            header[key] = (value, comment)
    return header
