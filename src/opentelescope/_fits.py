"""Open FITS images of other missions (JWST, Hubble) as a :class:`~.io.TelescopeImage`.

The image is the first ``SCI`` extension (or the primary HDU when it holds a 2-D image);
``ERR`` and ``DQ`` are read when present. Without ``DQ`` (drizzled/combined products
such as JWST ``_i2d`` or HST ``_drz``) the flags are derived like Roman L3: ``DO_NOT_USE``
where the weight (``WHT``) is not positive or the image is not finite. The WCS comes from
the ``SCI`` header (``astropy.wcs.WCS``); the level is L3 for combined products and L2
otherwise.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any, Literal

import astropy.units as u
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS, FITSFixedWarning

from ._meta import meta_number, meta_text
from .errors import UnreadableFile, UnsupportedLevel

__all__ = ["FITS_SUFFIXES", "fits_meta", "fits_summary", "is_fits", "open_fits_image"]

FITS_SUFFIXES = (".fits", ".fit", ".fts", ".fits.gz")
#: File suffixes of combined (L3) products.
_COMBINED = ("_i2d", "_drz", "_drc")
_RAW = ("_uncal", "_raw")
DO_NOT_USE = 1


def is_fits(path: Path) -> bool:
    return path.name.lower().endswith(FITS_SUFFIXES)


def _kind(path: Path) -> Literal["L1", "L2", "L3"]:
    stem = path.name.split(".", 1)[0].lower()
    if stem.endswith(_RAW):
        return "L1"
    return "L3" if stem.endswith(_COMBINED) else "L2"


def _open(path: Path) -> fits.HDUList:
    if not path.exists():
        raise UnreadableFile(f"no such file: {path}")
    if not path.is_file():
        raise UnreadableFile(f"not a file: {path}")
    try:
        return fits.open(path, memmap=False)
    except Exception as exc:
        raise UnreadableFile(
            f"{path.name} cannot be read as FITS ({type(exc).__name__}: {exc})"
        ) from exc


def _science_hdu(hdul: fits.HDUList, path: Path) -> Any:
    if "SCI" in hdul:
        return hdul["SCI"]
    for hdu in hdul:
        if hdu.data is not None and getattr(hdu.data, "ndim", 0) == 2:
            return hdu
    raise UnsupportedLevel(f"{path.name} has no 2-D image (no SCI extension)")


def _mission(header: Any) -> str | None:
    telescope = meta_text(header.get("TELESCOP"))
    return None if telescope is None else telescope.strip().upper()


def _wcs(header: Any) -> WCS | None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FITSFixedWarning)
        try:
            wcs = WCS(header)
        except Exception:
            return None
    return wcs if wcs.has_celestial else None


def _unit(header: Any) -> u.UnitBase:
    text = meta_text(header.get("BUNIT"))
    if text is None:
        return u.dimensionless_unscaled
    try:
        return u.Unit(text, parse_strict="silent")
    except (ValueError, TypeError):
        return u.dimensionless_unscaled


def open_fits_image(path: Path, *, apply_dq: bool = False, bad_bits: int | None = None) -> Any:
    """Open a JWST/HST FITS image; see :func:`opentelescope.io.open_image`."""
    from .io import TelescopeImage

    level = _kind(path)
    if level == "L1":
        raise UnsupportedLevel(
            f"{path.name} is a raw (L1) file: calibrate it with the mission pipeline, or "
            "download the L2/L3 product"
        )
    with _open(path) as hdul:
        sci = _science_hdu(hdul, path)
        header = sci.header
        primary = hdul[0].header
        data = np.array(sci.data, dtype=np.float32, copy=True)
        if data.ndim != 2:
            raise UnsupportedLevel(f"{path.name}: the science image is not 2-D ({data.ndim}-D)")
        err = (
            np.array(hdul["ERR"].data, dtype=np.float32, copy=True)
            if "ERR" in hdul and hdul["ERR"].data is not None
            else np.full_like(data, np.nan)
        )
        if "DQ" in hdul and hdul["DQ"].data is not None:
            dq = np.array(hdul["DQ"].data, dtype=np.uint32, copy=True)
            # non-finite pixels are always bad, whatever the mission's bits mean
            dq = np.where(np.isfinite(data), dq, dq | np.uint32(DO_NOT_USE)).astype(np.uint32)
        else:
            bad = ~np.isfinite(data)
            if "WHT" in hdul and hdul["WHT"].data is not None:
                bad |= np.asarray(hdul["WHT"].data) <= 0
            dq = np.where(bad, np.uint32(DO_NOT_USE), np.uint32(0)).astype(np.uint32)
        wcs = _wcs(header)
        meta = {
            "mission": _mission(primary) or _mission(header),
            "primary": {k: _plain(v) for k, v in primary.items() if k},
            "science": {k: _plain(v) for k, v in header.items() if k},
        }
        unit = _unit(header)
    if bad_bits is None:
        bad_bits = DO_NOT_USE
    if apply_dq:
        mask = (dq & np.uint32(bad_bits | DO_NOT_USE)) != 0
        data = np.ma.MaskedArray(data, mask=mask)
        err = np.ma.MaskedArray(err, mask=mask.copy())
    return TelescopeImage(
        data=data, err=err, dq=dq, wcs=wcs, meta=meta, level=level, unit=unit, path=path
    )


def fits_meta(path: Path) -> dict[str, Any]:
    """Primary and science headers as plain values (any level, raw files included)."""
    with _open(path) as hdul:
        primary = hdul[0].header
        header = hdul["SCI"].header if "SCI" in hdul else primary
        return {
            "mission": _mission(primary) or _mission(header),
            "primary": {k: _plain(v) for k, v in primary.items() if k},
            "science": {k: _plain(v) for k, v in header.items() if k},
        }


def fits_summary(path: Path) -> Any:
    """Summary of a JWST/HST FITS file; see :func:`opentelescope.io.summary`."""
    from .io import ImageSummary

    with _open(path) as hdul:
        primary = hdul[0].header
        try:
            sci = _science_hdu(hdul, path)
            header = sci.header
            shape = tuple(int(n) for n in sci.data.shape)
        except UnsupportedLevel:
            header, shape = primary, ()
        filter_ = _filter(primary)
        detector = meta_text(primary.get("DETECTOR"))
        exposure_time = meta_number(primary.get("EFFEXPTM")) or meta_number(primary.get("EXPTIME"))
        center = None
        source: Literal["wcs", "wcsinfo"] | None = None
        wcs = _wcs(header) if len(shape) == 2 else None
        if wcs is not None:
            ny, nx = shape
            sky = wcs.pixel_to_world((nx - 1) / 2, (ny - 1) / 2)
            if isinstance(sky, SkyCoord) and np.isfinite(sky.ra.deg) and np.isfinite(sky.dec.deg):
                center, source = SkyCoord(sky.ra, sky.dec, frame="icrs"), "wcs"
        if center is None:
            ra = meta_number(primary.get("TARG_RA") or primary.get("RA_TARG"))
            dec = meta_number(primary.get("TARG_DEC") or primary.get("DEC_TARG"))
            if ra is not None and dec is not None:
                center, source = SkyCoord(ra * u.deg, dec * u.deg, frame="icrs"), "wcsinfo"
        unit = _unit(header) if header is not primary else None
    return ImageSummary(
        path=path,
        level=_kind(path),
        filter=filter_,
        detector=detector,
        exposure_time=exposure_time,
        center=center,
        shape=shape,
        unit=unit,
        center_source=source,
    )


def _filter(header: Any) -> str | None:
    """``FILTER`` (JWST, WFC3), else the non-CLEAR one of ``FILTER1``/``FILTER2`` (ACS)."""
    single = meta_text(header.get("FILTER"))
    if single is not None:
        return single
    names = [meta_text(header.get(key)) for key in ("FILTER1", "FILTER2")]
    real = [n for n in names if n is not None and not n.upper().startswith("CLEAR")]
    return real[0] if real else None


def _plain(value: Any) -> Any:
    if isinstance(value, bool | int | str) or value is None:
        return value
    if isinstance(value, float):
        return value if np.isfinite(value) else None
    return str(value)
