"""Previews and PNG export of Roman images (FR-13, FR-14).

* :func:`preview` returns a matplotlib :class:`~matplotlib.figure.Figure` with the image,
  a colorbar labeled with the unit and, when the file has a WCS, RA/Dec axes. Invalid
  pixels are drawn in ``bad_color`` (cyan, outside the colormap) and named in a legend.
* :func:`save_png` writes a reduced PNG, without axes, for sharing: bad pixels are
  transparent.

Contrast: an :class:`~astropy.visualization.ImageNormalize` with a percentile interval
(default 0.5-99.5 %) and a stretch (default ``asinh``), computed over the valid pixels
only. Valid = not flagged with ``bad_bits`` in ``dq`` (default ``DO_NOT_USE``) and finite.

The default colormap is grayscale (a single-hue sequential map); any matplotlib colormap
name is accepted, preferably a perceptually uniform one (``viridis``, ``magma``...).
Figures are built without :mod:`matplotlib.pyplot`, so no window opens and no global
figure state is left behind.
"""

from __future__ import annotations

import math
import warnings
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
from astropy.nddata import block_reduce
from astropy.visualization import (
    AsinhStretch,
    AsymmetricPercentileInterval,
    ImageNormalize,
    LinearStretch,
    LogStretch,
    SqrtStretch,
)
from matplotlib.axes import Axes
from matplotlib.colors import Colormap, to_rgba
from matplotlib.figure import Figure
from matplotlib.image import imsave
from matplotlib.patches import Patch
from matplotlib.ticker import FormatStrFormatter
from numpy.typing import NDArray

from .errors import NoValidPixelsWarning, NoWcsWarning
from .io import DO_NOT_USE, TelescopeImage

__all__ = ["BAD_COLOR", "STRETCHES", "preview", "save_png"]

#: Accepted ``stretch`` names.
STRETCHES = {
    "asinh": AsinhStretch,
    "linear": LinearStretch,
    "log": LogStretch,
    "sqrt": SqrtStretch,
}
DEFAULT_PERCENTILES = (0.5, 99.5)
#: Preview color of invalid pixels: outside the gray, viridis and magma maps.
BAD_COLOR = "cyan"


def preview(
    image: TelescopeImage,
    *,
    stretch: str = "asinh",
    percentiles: tuple[float, float] = DEFAULT_PERCENTILES,
    cmap: str = "gray",
    ax: Axes | None = None,
    bad_bits: int = DO_NOT_USE,
    bad_color: str = BAD_COLOR,
) -> Figure:
    """Figure of ``image`` with a colorbar in its unit, and RA/Dec axes if it has a WCS.

    Args:
        image: from :func:`opentelescope.io.open_image`.
        stretch: one of :data:`STRETCHES`.
        percentiles: lower and upper percentile of the valid pixels mapped to black/white.
        cmap: matplotlib colormap name (grayscale by default).
        ax: draw into this axes instead of a new figure (its projection is kept); the
            colorbar is added to the figure or subfigure that holds it, and the root
            Figure is returned.
        bad_bits: ``dq`` bits that make a pixel invalid.
        bad_color: color of invalid pixels, outside the colormap so they are not mistaken
            for bright ones; a legend names them.

    Raises:
        ValueError: unknown ``stretch`` or ``cmap``, or invalid ``percentiles``.

    Warns:
        NoWcsWarning: no WCS; the axes are in pixels.
        NoValidPixelsWarning: every pixel is bad; the axes are in pixels.
    """
    colormap = _colormap(cmap)
    colormap = colormap.with_extremes(bad=_color(bad_color))
    bad = _bad_mask(image, bad_bits)
    data = np.ma.MaskedArray(np.asarray(image.data, dtype=np.float32), mask=bad)
    norm = _normalize(data.compressed(), stretch, percentiles)

    use_wcs = image.wcs is not None and norm is not None
    if image.wcs is None:
        warnings.warn(
            f"{image.path.name} has no WCS: the preview axes are in pixels",
            NoWcsWarning,
            stacklevel=2,
        )
    if norm is None:
        warnings.warn(
            f"{image.path.name}: every pixel is flagged bad or not finite; "
            "nothing to display, the preview axes are in pixels",
            NoValidPixelsWarning,
            stacklevel=2,
        )

    created = ax is None
    if ax is None:
        fig = Figure(figsize=(7, 6), layout="constrained")
        ax = fig.add_subplot(projection=image.wcs) if use_wcs else fig.add_subplot()
    else:
        fig = _root_figure(ax)
    container = ax.figure  # the figure or subfigure holding ax: colorbar goes next to it
    shown = ax.imshow(data, origin="lower", cmap=colormap, norm=norm, interpolation="nearest")

    if use_wcs and hasattr(ax, "coords"):
        ax.coords[0].set_axislabel("RA")
        ax.coords[1].set_axislabel("Dec")
    else:
        ax.set_xlabel("x [pixel]")
        ax.set_ylabel("y [pixel]")
    colorbar = container.colorbar(shown, ax=ax)
    colorbar.set_label(image.unit.to_string())
    if norm is not None:
        # Ticks evenly spaced along the bar (the stretch compresses data-space ticks).
        colorbar.set_ticks(norm.inverse(np.linspace(0.0, 1.0, 6)))
        colorbar.ax.yaxis.set_major_formatter(FormatStrFormatter("%.3g"))
    if bad.any() and norm is not None:
        handle = Patch(facecolor=bad_color, edgecolor="none", label="flagged or non-finite pixel")
        if created:
            fig.legend(handles=[handle], loc="outside lower center", frameon=False)
        else:
            ax.legend(handles=[handle], loc="upper right", fontsize="small")
    return fig


def save_png(
    image: TelescopeImage,
    path: Path | str,
    *,
    size: int = 2048,
    stretch: str = "asinh",
    percentiles: tuple[float, float] = DEFAULT_PERCENTILES,
    cmap: str = "gray",
    bad_bits: int = DO_NOT_USE,
) -> Path:
    """Write a reduced PNG of ``image`` without axes and return its path.

    The image is reduced by block mean with the factor ``ceil(max(shape) / size)``, so the
    PNG's longer side is at most ``size`` (rows/columns that do not fill a whole block at
    the far edges are dropped). Each reduced pixel is the mean of the valid pixels of its
    block; it is transparent (alpha 0) only when its block has no valid pixel, and opaque
    otherwise. At full size (factor 1) that means exactly the bad pixels are transparent.

    Raises:
        ValueError: ``size < 1``, unknown ``stretch`` or ``cmap``, invalid ``percentiles``.

    Warns:
        NoValidPixelsWarning: every pixel is bad; the PNG is fully transparent.
    """
    if size < 1:
        raise ValueError(f"size must be at least 1, got {size}")
    colormap = _colormap(cmap)
    bad = _bad_mask(image, bad_bits)
    data = np.where(bad, np.float32(0), np.asarray(image.data, dtype=np.float32))

    factor = math.ceil(max(image.shape) / size)
    if min(image.shape) // factor == 0:
        raise ValueError(
            f"size={size} is too small for a {image.shape[1]}x{image.shape[0]} image: the "
            "shorter side would be reduced to 0 pixels"
        )
    if factor > 1:
        data, bad = _reduce(data, bad, factor)

    norm = _normalize(data[~bad], stretch, percentiles)
    if norm is None:
        warnings.warn(
            f"{image.path.name}: every pixel is flagged bad or not finite; "
            "the PNG is fully transparent",
            NoValidPixelsWarning,
            stacklevel=2,
        )
        rgba = np.zeros((*data.shape, 4))
    else:
        rgba = colormap(np.asarray(norm(data)))
        rgba[..., 3] = np.where(bad, 0.0, 1.0)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    imsave(path, rgba, origin="lower", format="png")
    return path


def _root_figure(ax: Axes) -> Figure:
    """The top-level Figure of ``ax``, also when ``ax`` lives in a SubFigure."""
    node: Any = ax.figure
    while node is not None and not isinstance(node, Figure):
        parent = getattr(node, "figure", None)
        node = None if parent is node else parent
    if node is None:
        raise ValueError("ax is not attached to a matplotlib Figure")
    return node


def _reduce(
    data: NDArray[np.float32], bad: NDArray[np.bool_], factor: int
) -> tuple[NDArray[np.float32], NDArray[np.bool_]]:
    """Block-reduce ``data`` by ``factor``, averaging only the valid pixels of each block.

    Returns the reduced image and its bad mask: a block is bad only when none of its pixels
    is valid (real L2 files have ~1% bad pixels spread over the detector, so marking a block
    bad as soon as one pixel is bad blanks a large part of the image).
    """
    valid = ~bad
    total = block_reduce(np.where(valid, data, np.float32(0)), factor, func=np.sum)
    count = block_reduce(valid.astype(np.float32), factor, func=np.sum)
    empty = count == 0
    mean = np.divide(total, count, out=np.zeros_like(total), where=~empty)
    return mean.astype(np.float32), np.asarray(empty)


def _bad_mask(image: TelescopeImage, bad_bits: int) -> NDArray[np.bool_]:
    """Pixels flagged with ``bad_bits``, not finite, or masked in ``image.data``."""
    data = np.ma.getdata(image.data)
    bad = ((image.dq & np.uint32(bad_bits)) != 0) | ~np.isfinite(data)
    return np.asarray(bad | np.ma.getmaskarray(image.data))


def _normalize(
    values: NDArray[Any], stretch: str, percentiles: tuple[float, float]
) -> ImageNormalize | None:
    """Normalization fitted to the valid ``values``; ``None`` if there are none."""
    if stretch not in STRETCHES:
        raise ValueError(f"unknown stretch {stretch!r}; use one of {', '.join(STRETCHES)}")
    pmin, pmax = percentiles
    if not 0 <= pmin < pmax <= 100:
        raise ValueError(f"percentiles must satisfy 0 <= low < high <= 100, got {percentiles}")
    if values.size == 0:
        return None
    interval = AsymmetricPercentileInterval(pmin, pmax)
    vmin, vmax = interval.get_limits(values)
    if not vmax > vmin:  # flat image: avoid a zero-width interval
        vmin, vmax = vmin - 0.5, vmax + 0.5
    # clip=False: astropy's clip=True drops the mask (masked pixels become 1, i.e. white);
    # values outside [vmin, vmax] are clamped by the colormap anyway.
    return ImageNormalize(vmin=vmin, vmax=vmax, stretch=STRETCHES[stretch](), clip=False)


def _color(name: str) -> tuple[float, float, float, float]:
    try:
        return to_rgba(name)
    except ValueError:
        raise ValueError(f"unknown color {name!r}") from None


def _colormap(name: str) -> Colormap:
    try:
        cmap = matplotlib.colormaps[name].copy()
    except KeyError:
        raise ValueError(
            f"unknown colormap {name!r}; use a matplotlib name such as gray, viridis, magma"
        ) from None
    # transparent bad pixels (the default bad color is transparent black)
    return cmap.with_extremes(bad=(0.0, 0.0, 0.0, 0.0))
