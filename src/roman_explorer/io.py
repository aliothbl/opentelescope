"""Open Roman WFI ASDF files (FR-7 to FR-10).

* :func:`open_image` returns a :class:`RomanImage` for L2 (``ImageModel``, one detector) and
  L3 (``MosaicModel``) files: image, uncertainty, quality flags, WCS, metadata and unit.
  The arrays are copied before the file is closed, so no file handle stays open.
* :func:`read_meta` returns the metadata of any Roman file, L1 included, as plain Python
  values (JSON-serializable).
* :func:`summary` returns an :class:`ImageSummary` (level, filter, detector, exposure time,
  center, shape, unit) for L1, L2 and L3 files.

L1 files are raw ramps: reducing them is the job of ``romancal``, so asking for their image
raises :class:`~roman_explorer.errors.UnsupportedLevel`.

Quality flags: L2 files carry a ``dq`` array. In ``roman_datamodels`` 0.22, L3 mosaics have
no ``dq`` array; their ``dq`` is derived here as ``DO_NOT_USE`` where the mosaic has no
coverage (``weight <= 0``) or the image is not finite, and 0 elsewhere.
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Mapping
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import asdf
import astropy.units as u
import numpy as np
import roman_datamodels as rdm
from astropy.coordinates import SkyCoord
from astropy.table import Table
from astropy.time import Time
from numpy.typing import NDArray
from roman_datamodels import datamodels as dm
from roman_datamodels.dqflags import pixel as dqflags

from .errors import UnreadableFile, UnsupportedLevel

__all__ = [
    "DO_NOT_USE",
    "ImageSummary",
    "Level",
    "RomanImage",
    "open_image",
    "read_meta",
    "summary",
]

#: Default ``bad_bits``: only pixels flagged ``DO_NOT_USE`` are treated as bad.
DO_NOT_USE: int = int(dqflags.DO_NOT_USE)

Level = Literal["L1", "L2", "L3"]

_MJY_SR = u.Unit("MJy/sr")
_DN_S = u.Unit("DN/s")
_DN = u.Unit("DN")
# Values the Roman schemas use for "not set".
_PLACEHOLDERS = (-999999, 999999)


@dataclass(frozen=True, eq=False)
class RomanImage:
    """Image data of an L2 or L3 Roman file.

    With ``apply_dq=True`` in :func:`open_image`, ``data`` and ``err`` are
    :class:`numpy.ma.MaskedArray` masked where ``dq & bad_bits != 0``; the raw flags stay in
    ``dq``. ``meta`` holds plain Python values; the WCS is in ``wcs`` (``None`` if the file
    has none).

    In L2, ``apply_dq`` masks flagged pixels only: a non-finite pixel with ``dq == 0`` stays
    unmasked. In L3 the derived ``dq`` already flags non-finite pixels.
    """

    data: NDArray[Any]
    err: NDArray[Any]
    dq: NDArray[np.uint32]
    wcs: Any
    meta: dict[str, Any]
    level: Literal["L2", "L3"]
    unit: u.UnitBase
    path: Path

    @property
    def shape(self) -> tuple[int, int]:
        ny, nx = self.data.shape
        return int(ny), int(nx)


@dataclass(frozen=True)
class ImageSummary:
    """Quick-look summary of a Roman file; ``str()`` renders it as a text table."""

    path: Path
    level: Level
    filter: str | None
    detector: str | None
    exposure_time: float | None
    center: SkyCoord | None
    shape: tuple[int, ...]
    unit: u.UnitBase | None
    center_source: Literal["wcs", "wcsinfo"] | None = field(default=None)

    def __str__(self) -> str:
        center = "unknown"
        if self.center is not None:
            # astropy 8 + numpy 2.4 emit a spurious "invalid value" RuntimeWarning here.
            with np.errstate(invalid="ignore"):
                radec = self.center.to_string("hmsdms", precision=2)
            deg = f"{self.center.ra.deg:.6f} {self.center.dec.deg:+.6f} deg"
            center = f"{radec} ({deg}, from {self.center_source})"
        rows = [
            ("file", self.path.name),
            ("level", self.level),
            ("filter", self.filter or "unknown"),
            ("detector", self.detector or "-"),
            (
                "exposure time",
                "unknown" if self.exposure_time is None else f"{self.exposure_time:g} s",
            ),
            ("center", center),
            ("shape", " x ".join(str(n) for n in self.shape)),
            ("unit", "unknown" if self.unit is None else self.unit.to_string()),
        ]
        width = max(len(name) for name, _ in rows)
        return "\n".join(f"{name:<{width}}  {value}" for name, value in rows)


def open_image(
    path: Path | str, *, apply_dq: bool = False, bad_bits: int = DO_NOT_USE
) -> RomanImage:
    """Open an L2 or L3 file.

    Args:
        path: the ASDF file.
        apply_dq: return ``data`` and ``err`` as masked arrays, masked where
            ``dq & bad_bits != 0``.
        bad_bits: the ``dq`` bits that make a pixel bad (default ``DO_NOT_USE`` only).

    Raises:
        UnreadableFile: missing file, not ASDF or not a Roman product.
        UnsupportedLevel: an L1 (raw ramp) file, or a Roman product that is not a WFI
            image (catalog, reference file...).
    """
    path = Path(path)
    with _open(path) as model:
        level = _level(model, path)
        if level == "L1":
            raise UnsupportedLevel(
                f"{path.name} is an L1 file ({type(model).__name__}): its image is a set of "
                "raw ramps; use romancal to reduce it, or read its metadata with read_meta"
            )
        data = np.array(model.data, dtype=np.float32, copy=True)
        err = np.array(model.err, dtype=np.float32, copy=True)
        if level == "L2":
            dq = np.array(model.dq, dtype=np.uint32, copy=True)
        else:
            weight = np.asarray(model.weight)
            bad = (weight <= 0) | ~np.isfinite(data)
            dq = np.where(bad, np.uint32(DO_NOT_USE), np.uint32(0)).astype(np.uint32)
        wcs = model.meta.get("wcs")
        meta: dict[str, Any] = _plain(model.meta)
        unit = _infer_unit(model, level)

    if apply_dq:
        mask = (dq & np.uint32(bad_bits)) != 0
        data = np.ma.MaskedArray(data, mask=mask)
        err = np.ma.MaskedArray(err, mask=mask.copy())
    return RomanImage(
        data=data, err=err, dq=dq, wcs=wcs, meta=meta, level=level, unit=unit, path=path
    )


def read_meta(path: Path | str) -> dict[str, Any]:
    """Metadata of a Roman file (L1, L2, L3 or any other product with metadata).

    Values are plain Python (JSON-serializable; non-finite floats become ``None``). The WCS
    object is left out (it is not serializable); use :func:`open_image` for it.

    Raises:
        UnreadableFile: missing file, not ASDF or not a Roman product.
        UnsupportedLevel: a Roman product without metadata.
    """
    path = Path(path)
    with _open(path) as model:
        node = getattr(model, "meta", None)
        if not isinstance(node, Mapping):
            raise UnsupportedLevel(f"{path.name} ({type(model).__name__}) has no metadata")
        meta: dict[str, Any] = _plain(node)
        return meta


def summary(path: Path | str) -> ImageSummary:
    """Summary of a WFI L1, L2 or L3 file.

    The center is the WCS evaluated at the central pixel; without a WCS it falls back to
    ``meta.wcsinfo.ra_ref/dec_ref`` when those are set, otherwise it is ``None``.

    Raises:
        UnreadableFile: missing file, not ASDF or not a Roman product.
        UnsupportedLevel: a Roman product that is not a WFI image (catalog, reference...).
    """
    path = Path(path)
    with _open(path) as model:
        level = _level(model, path)
        meta = model.meta
        shape = tuple(int(n) for n in model.data.shape)
        if level == "L3":
            filter_ = _value(meta.get("basic", {}).get("optical_element"))
            detector = None
            resample = meta.get("resample", {})
            basic = meta.get("basic", {})
            exposure_time = _number(resample.get("product_exposure_time"))
            if exposure_time is None:
                exposure_time = _number(basic.get("max_exposure_time"))
        else:
            instrument = meta.get("instrument", {})
            filter_ = _value(instrument.get("optical_element"))
            detector = _value(instrument.get("detector"))
            exposure_time = _number(meta.get("exposure", {}).get("exposure_time"))
        center, source = _center(meta, shape[-2:])
        unit = _infer_unit(model, level)
    return ImageSummary(
        path=path,
        level=level,
        filter=filter_,
        detector=detector,
        exposure_time=exposure_time,
        center=center,
        shape=shape,
        unit=unit,
        center_source=source,
    )


@contextmanager
def _open(path: Path) -> Iterator[Any]:
    """``roman_datamodels.open`` with its failures turned into :class:`UnreadableFile`."""
    if not path.exists():
        raise UnreadableFile(f"no such file: {path}")
    if not path.is_file():
        raise UnreadableFile(f"not a file: {path}")
    # Open with asdf first so the file is closed even when roman_datamodels rejects it
    # (rdm.open(path) leaks the handle of a non-Roman ASDF file).
    with ExitStack() as stack:
        try:
            asdf_file = stack.enter_context(asdf.open(path))
            model = stack.enter_context(rdm.open(asdf_file))
        except Exception as exc:  # ValueError (not ASDF), KeyError (not Roman), ...
            raise UnreadableFile(
                f"{path.name} cannot be read as a Roman data product "
                f"({type(exc).__name__}: {exc}); it may not be a Roman ASDF file, "
                "or it may need a newer roman_datamodels"
            ) from exc
        yield model


def _level(model: Any, path: Path) -> Level:
    if isinstance(model, dm.ImageModel):
        return "L2"
    if isinstance(model, dm.MosaicModel):
        return "L3"
    if isinstance(model, dm.ScienceRawModel):
        return "L1"
    raise UnsupportedLevel(
        f"{path.name} ({type(model).__name__}) is not a WFI L1/L2/L3 image product"
    )


def _infer_unit(model: Any, level: Level) -> u.UnitBase:
    """L3 is always MJy/sr; L2 is MJy/sr once flux-calibrated, DN/s before; L1 is DN."""
    if level == "L3":
        return _MJY_SR
    if level == "L1":
        return _DN
    flux = model.meta.get("cal_step", {}).get("flux")
    return _MJY_SR if str(flux) == "COMPLETE" else _DN_S


def _center(
    meta: Mapping[str, Any], shape: tuple[int, ...]
) -> tuple[SkyCoord | None, Literal["wcs", "wcsinfo"] | None]:
    wcs = meta.get("wcs")
    if wcs is not None and len(shape) == 2:
        ny, nx = shape
        ra, dec = wcs((nx - 1) / 2, (ny - 1) / 2)
        if math.isfinite(ra) and math.isfinite(dec):
            return SkyCoord(ra * u.deg, dec * u.deg, frame="icrs"), "wcs"
    wcsinfo = meta.get("wcsinfo", {})
    ra_ref = _number(wcsinfo.get("ra_ref"))
    dec_ref = _number(wcsinfo.get("dec_ref"))
    if ra_ref is not None and dec_ref is not None:
        return SkyCoord(ra_ref * u.deg, dec_ref * u.deg, frame="icrs"), "wcsinfo"
    return None, None


def _number(value: Any) -> float | None:
    """A float, or ``None`` for missing, placeholder or non-finite values."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number in _PLACEHOLDERS:
        return None
    return number


def _value(value: Any) -> str | None:
    """A string, or ``None`` for missing or placeholder values."""
    if value is None:
        return None
    text = str(value)
    return None if text in ("", "?", "N/A") else text


def _plain(node: Any) -> Any:
    """Convert a ``roman_datamodels`` node tree into JSON-serializable Python values."""
    if isinstance(node, Mapping):
        return {
            str(key): _plain(value)
            for key, value in node.items()
            if key != "wcs" and not _is_wcs(value)
        }
    if isinstance(node, Time):
        return str(node.isot)
    if isinstance(node, Table):
        return [{name: _plain(row[name]) for name in node.colnames} for row in node]
    if isinstance(node, str):
        return str(node)
    if isinstance(node, float) and not math.isfinite(node):
        return None
    if isinstance(node, bool | int | float) or node is None:
        return node
    if isinstance(node, u.Quantity):
        return {"value": _plain(node.value), "unit": node.unit.to_string()}
    if isinstance(node, np.generic):
        return _plain(node.item())
    if isinstance(node, np.ndarray):
        return _plain(node.tolist())
    if isinstance(node, list | tuple) or hasattr(node, "__iter__"):
        return [_plain(item) for item in node]
    return str(node)


def _is_wcs(value: Any) -> bool:
    return type(value).__module__.startswith("gwcs")
