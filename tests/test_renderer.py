"""Tests for ascii_converter.renderer."""

import pytest
from PIL import Image

from ascii_converter.renderer import render_grid


def _simple_grid(rows: int = 3, cols: int = 5) -> list[list[tuple[str, tuple[int, int, int]]]]:
    return [
        [("A", (255, 0, 0)) for _ in range(cols)]
        for _ in range(rows)
    ]


class TestRenderGrid:
    def test_returns_pil_image(self):
        img = render_grid(_simple_grid())
        assert isinstance(img, Image.Image)

    def test_rgb_mode(self):
        img = render_grid(_simple_grid())
        assert img.mode == "RGB"

    def test_image_not_empty(self):
        img = render_grid(_simple_grid(3, 5))
        assert img.width > 0 and img.height > 0

    def test_larger_grid_produces_larger_image(self):
        small = render_grid(_simple_grid(2, 4), font_size=10)
        large = render_grid(_simple_grid(8, 20), font_size=10)
        assert large.width > small.width
        assert large.height > small.height

    def test_empty_grid_returns_1x1(self):
        img = render_grid([])
        assert img.size == (1, 1)

    def test_background_colour(self):
        bg = (30, 30, 30)
        img = render_grid(_simple_grid(1, 1), bg_color=bg)
        # Corner pixel should be bg (padding area)
        assert img.getpixel((0, 0)) == bg

    def test_larger_font_produces_larger_image(self):
        small = render_grid(_simple_grid(2, 5), font_size=8)
        large = render_grid(_simple_grid(2, 5), font_size=24)
        # At least one dimension should be larger
        assert large.width >= small.width or large.height >= small.height
