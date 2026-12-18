from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.visualization.wcsaxes import WCSAxes
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.image import imread

from opentelescope import io, viz
from opentelescope.errors import NoValidPixelsWarning, NoWcsWarning

from .conftest import (
    BOTH_FLAGS_PIXEL,
    DO_NOT_USE_PIXELS,
    L3_NAN_PIXEL,
    L3_NO_COVERAGE_PIXELS,
    RECT_SHAPE,
    SATURATED_PIXEL,
    SHAPE,
)

BAD_PIXELS = {*DO_NOT_USE_PIXELS, BOTH_FLAGS_PIXEL}


def _read_png(path: Path) -> np.ndarray[Any, Any]:
    """RGBA floats in data orientation (row 0 = y = 0): save_png writes origin='lower'."""
    return np.flipud(imread(path))


def _all_bad(image: io.TelescopeImage) -> io.TelescopeImage:
    return dataclasses.replace(image, dq=np.full(image.dq.shape, io.DO_NOT_USE, np.uint32))


def _draw(fig: Figure) -> None:
    FigureCanvasAgg(fig).draw()


class TestPreview:
    def test_wcs_axes_labels_and_colorbar(self, l2_path: Path) -> None:
        fig = viz.preview(io.open_image(l2_path))
        image_ax, colorbar_ax = fig.axes
        assert isinstance(image_ax, WCSAxes)
        assert image_ax.coords[0].get_axislabel() == "RA"
        assert image_ax.coords[1].get_axislabel() == "Dec"
        assert colorbar_ax.get_ylabel() == "MJy / sr"
        _draw(fig)

    def test_unit_before_flux_calibration(self, l2_dn_path: Path) -> None:
        fig = viz.preview(io.open_image(l2_dn_path))
        assert fig.axes[1].get_ylabel() == "DN / s"

    def test_default_colormap_is_gray(self, l2_path: Path) -> None:
        fig = viz.preview(io.open_image(l2_path))
        assert fig.axes[0].images[0].get_cmap().name == "gray"

    def test_bad_pixels_are_masked_and_excluded_from_contrast(self, l2_path: Path) -> None:
        image = io.open_image(l2_path)
        image.data[DO_NOT_USE_PIXELS[0]] = 1e9  # would dominate the 99.5 percentile
        fig = viz.preview(image)
        shown = fig.axes[0].images[0]
        array = shown.get_array()
        assert np.ma.getmaskarray(array)[DO_NOT_USE_PIXELS[0]]
        assert not np.ma.getmaskarray(array)[SATURATED_PIXEL]
        assert shown.norm.vmax < 1e6

    def test_bad_pixels_use_bad_color_not_a_colormap_color(self, l2_path: Path) -> None:
        fig = viz.preview(io.open_image(l2_path))
        shown = fig.axes[0].images[0]
        rgba = shown.to_rgba(shown.norm(shown.get_array()))
        for yx in BAD_PIXELS:
            assert tuple(rgba[yx]) == (0.0, 1.0, 1.0, 1.0)  # cyan, not white
        assert tuple(rgba[SATURATED_PIXEL])[:3] != (0.0, 1.0, 1.0)

    def test_bad_pixel_legend(self, l2_path: Path) -> None:
        fig = viz.preview(io.open_image(l2_path))
        (legend,) = fig.legends
        assert [t.get_text() for t in legend.get_texts()] == ["flagged or non-finite pixel"]
        clean = dataclasses.replace(io.open_image(l2_path), dq=np.zeros(SHAPE, np.uint32))
        assert viz.preview(clean).legends == []

    def test_colorbar_ticks_evenly_spaced_on_the_bar(self, l2_path: Path) -> None:
        fig = viz.preview(io.open_image(l2_path))
        shown = fig.axes[0].images[0]
        ticks = fig.axes[1].get_yticks()
        positions = np.asarray(shown.norm(ticks))
        np.testing.assert_allclose(np.diff(positions), 0.2, atol=1e-6)

    def test_custom_bad_color(self, l2_path: Path) -> None:
        fig = viz.preview(io.open_image(l2_path), bad_color="magenta")
        shown = fig.axes[0].images[0]
        rgba = shown.to_rgba(shown.norm(shown.get_array()))
        assert tuple(rgba[DO_NOT_USE_PIXELS[0]]) == (1.0, 0.0, 1.0, 1.0)

    def test_l3(self, l3_path: Path) -> None:
        fig = viz.preview(io.open_image(l3_path))
        assert isinstance(fig.axes[0], WCSAxes)
        _draw(fig)

    def test_without_wcs_warns_and_uses_pixel_axes(self, l2_nowcs_path: Path) -> None:
        with pytest.warns(NoWcsWarning, match="pixels"):
            fig = viz.preview(io.open_image(l2_nowcs_path))
        ax = fig.axes[0]
        assert not isinstance(ax, WCSAxes)
        assert ax.get_xlabel() == "x [pixel]"
        assert ax.get_ylabel() == "y [pixel]"
        _draw(fig)

    def test_all_bad_warns_and_uses_pixel_axes(self, l2_path: Path) -> None:
        with pytest.warns(NoValidPixelsWarning, match="every pixel"):
            fig = viz.preview(_all_bad(io.open_image(l2_path)))
        assert not isinstance(fig.axes[0], WCSAxes)
        _draw(fig)

    def test_external_axes(self, l2_path: Path) -> None:
        fig = Figure()
        ax = fig.add_subplot()
        assert viz.preview(io.open_image(l2_path), ax=ax) is fig
        assert ax.images

    def test_axes_in_a_subfigure(self, l2_path: Path) -> None:
        fig = Figure()
        left, _ = fig.subfigures(1, 2)
        ax = left.add_subplot()
        assert viz.preview(io.open_image(l2_path), ax=ax) is fig
        assert ax.images
        assert len(left.axes) == 2  # the image axes and its colorbar, in the subfigure
        _draw(fig)

    def test_detached_axes_is_rejected(self) -> None:
        class Detached:
            figure = None

        with pytest.raises(ValueError, match="not attached"):
            viz._root_figure(Detached())  # type: ignore[arg-type]

    def test_options(self, l2_path: Path) -> None:
        image = io.open_image(l2_path)
        for stretch in viz.STRETCHES:
            fig = viz.preview(image, stretch=stretch, percentiles=(1, 99), cmap="viridis")
            assert fig.axes[0].images[0].get_cmap().name == "viridis"

    def test_masked_input(self, l2_path: Path) -> None:
        fig = viz.preview(io.open_image(l2_path, apply_dq=True))
        assert np.ma.getmaskarray(fig.axes[0].images[0].get_array())[DO_NOT_USE_PIXELS[1]]

    def test_flat_image(self, l2_path: Path) -> None:
        image = io.open_image(l2_path)
        flat = dataclasses.replace(image, data=np.ones(SHAPE, np.float32))
        _draw(viz.preview(flat))


class TestInvalidOptions:
    @pytest.mark.parametrize(
        ("kwargs", "match"),
        [
            ({"stretch": "histeq"}, "unknown stretch 'histeq'; use one of asinh, linear"),
            ({"cmap": "nope"}, "unknown colormap 'nope'"),
            ({"percentiles": (99.0, 1.0)}, "percentiles"),
            ({"percentiles": (-1.0, 50.0)}, "percentiles"),
        ],
    )
    def test_preview_and_png(
        self, l2_path: Path, tmp_path: Path, kwargs: dict[str, Any], match: str
    ) -> None:
        image = io.open_image(l2_path)
        with pytest.raises(ValueError, match=match):
            viz.preview(image, **kwargs)
        with pytest.raises(ValueError, match=match):
            viz.save_png(image, tmp_path / "x.png", **kwargs)
        assert not (tmp_path / "x.png").exists()

    def test_bad_color(self, l2_path: Path) -> None:
        with pytest.raises(ValueError, match="unknown color 'notacolor'"):
            viz.preview(io.open_image(l2_path), bad_color="notacolor")

    def test_too_elongated_for_size(self, l2_rect_path: Path, tmp_path: Path) -> None:
        image = io.open_image(l2_rect_path)  # 48 x 80
        tall = dataclasses.replace(
            image, data=np.ones((2, 80), np.float32), dq=np.zeros((2, 80), np.uint32)
        )
        with pytest.raises(ValueError, match="too small"):
            viz.save_png(tall, tmp_path / "x.png", size=10)

    def test_size(self, l2_path: Path, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="size"):
            viz.save_png(io.open_image(l2_path), tmp_path / "x.png", size=0)


class TestSavePng:
    def test_full_size_alpha_exactly_on_bad_pixels(self, l2_path: Path, tmp_path: Path) -> None:
        out = viz.save_png(io.open_image(l2_path), tmp_path / "sub" / "l2.png")
        assert out == tmp_path / "sub" / "l2.png"
        png = _read_png(out)
        assert png.shape == (*SHAPE, 4)
        alpha = png[..., 3]
        transparent = {(int(y), int(x)) for y, x in zip(*np.nonzero(alpha == 0), strict=True)}
        assert transparent == BAD_PIXELS
        assert np.all(alpha[alpha != 0] == 1.0)  # 255 in the 8-bit file
        assert alpha[SATURATED_PIXEL] == 1.0

    def test_grayscale_by_default(self, l2_path: Path, tmp_path: Path) -> None:
        png = _read_png(viz.save_png(io.open_image(l2_path), tmp_path / "l2.png"))
        rgb = png[..., :3]
        assert np.all(rgb[..., 0] == rgb[..., 1]) and np.all(rgb[..., 1] == rgb[..., 2])
        # The source (a Gaussian at the image center) is brighter than the background.
        assert rgb[32, 32, 0] > rgb[5, 60, 0]

    @pytest.mark.parametrize(("size", "factor"), [(16, 4), (20, 4), (32, 2), (63, 2), (64, 1)])
    def test_reduced(self, l2_path: Path, tmp_path: Path, size: int, factor: int) -> None:
        png = _read_png(viz.save_png(io.open_image(l2_path), tmp_path / "r.png", size=size))
        assert max(png.shape[:2]) <= size
        assert png.shape[:2] == (SHAPE[0] // factor, SHAPE[1] // factor)
        # A block is transparent only when none of its pixels is valid: at factor 1 that is
        # exactly the bad pixels; the fixtures' isolated bad pixels never fill a whole block.
        expected = BAD_PIXELS if factor == 1 else set()
        transparent = {(int(y), int(x)) for y, x in zip(*np.nonzero(png[..., 3] == 0), strict=True)}
        assert transparent == expected

    def test_reduced_block_is_the_mean_of_its_valid_pixels(self) -> None:
        # BUG-02: bad pixels were zeroed and averaged in, and any bad pixel blanked its block.
        data = np.array([[1, 3, 5, 5], [100, 2, 5, 5]], dtype=np.float32)
        bad = np.array([[False, False, True, True], [True, False, True, True]])
        mean, block_bad = viz._reduce(data, bad, 2)
        np.testing.assert_array_equal(mean, [[2.0, 0.0]])  # (1 + 3 + 2) / 3; the 100 is bad
        np.testing.assert_array_equal(block_bad, [[False, True]])  # only the all-bad block

    def test_real_like_bad_pixel_density_keeps_the_png_opaque(
        self, l2_path: Path, tmp_path: Path
    ) -> None:
        # BUG-02: ~1% scattered DO_NOT_USE pixels (as in real L2 files) made 7-23% of the
        # reduced PNG transparent. Now a block is transparent only when it has no valid pixel.
        image = io.open_image(l2_path)
        rng = np.random.default_rng(0)
        dq = np.where(rng.random(SHAPE) < 0.01, np.uint32(io.DO_NOT_USE), np.uint32(0))
        dq[:8, :8] = io.DO_NOT_USE  # one fully bad 8x8 block stays transparent
        image = dataclasses.replace(image, dq=dq.astype(np.uint32))
        alpha = _read_png(viz.save_png(image, tmp_path / "d.png", size=8))[..., 3]
        assert alpha.shape == (8, 8)
        assert alpha[0, 0] == 0
        assert int(np.count_nonzero(alpha == 0)) == 1

    def test_non_square(self, l2_rect_path: Path, tmp_path: Path) -> None:
        png = _read_png(viz.save_png(io.open_image(l2_rect_path), tmp_path / "r.png", size=40))
        assert png.shape[:2] == (RECT_SHAPE[0] // 2, RECT_SHAPE[1] // 2)

    def test_non_finite_pixels_are_transparent(self, l2_path: Path, tmp_path: Path) -> None:
        image = io.open_image(l2_path)
        image.data[10, 50] = np.nan
        image.data[11, 50] = np.inf
        alpha = _read_png(viz.save_png(image, tmp_path / "n.png"))[..., 3]
        assert alpha[10, 50] == 0 and alpha[11, 50] == 0

    def test_custom_bad_bits(self, l2_path: Path, tmp_path: Path) -> None:
        image = io.open_image(l2_path)
        alpha = _read_png(viz.save_png(image, tmp_path / "s.png", bad_bits=2))[..., 3]
        assert alpha[SATURATED_PIXEL] == 0
        assert alpha[DO_NOT_USE_PIXELS[0]] == 1.0  # DO_NOT_USE alone is not in bad_bits=2

    def test_l3_derived_dq(self, l3_path: Path, tmp_path: Path) -> None:
        alpha = _read_png(viz.save_png(io.open_image(l3_path), tmp_path / "l3.png"))[..., 3]
        for yx in (*L3_NO_COVERAGE_PIXELS, L3_NAN_PIXEL):
            assert alpha[yx] == 0

    def test_all_bad_is_fully_transparent(self, l2_path: Path, tmp_path: Path) -> None:
        with pytest.warns(NoValidPixelsWarning, match="fully transparent"):
            out = viz.save_png(_all_bad(io.open_image(l2_path)), tmp_path / "b.png")
        assert np.all(_read_png(out)[..., 3] == 0)

    def test_colormap(self, l2_path: Path, tmp_path: Path) -> None:
        png = _read_png(viz.save_png(io.open_image(l2_path), tmp_path / "c.png", cmap="viridis"))
        assert not np.all(png[..., 0] == png[..., 2])
