"""Tests for ascii_converter.core."""

import numpy as np
import pytest
from PIL import Image

from ascii_converter.core import ASCII_RAMP_DETAILED, ASCII_RAMP_SIMPLE, image_to_ascii


def _make_image(width: int = 40, height: int = 30, color=(128, 64, 200)) -> Image.Image:
    img = Image.new("RGB", (width, height), color)
    return img


class TestImageToAscii:
    def test_returns_list_of_lists(self):
        grid = image_to_ascii(_make_image(), cols=20)
        assert isinstance(grid, list)
        assert all(isinstance(row, list) for row in grid)

    def test_cols_respected(self):
        grid = image_to_ascii(_make_image(), cols=30)
        assert all(len(row) == 30 for row in grid)

    def test_rows_reasonable(self):
        """Rows should be << cols due to aspect correction."""
        grid = image_to_ascii(_make_image(width=100, height=50), cols=100)
        # With CHAR_ASPECT=0.45 and h/w=0.5, rows ≈ 100*0.5*0.45 = 22
        assert 5 < len(grid) < 100

    def test_each_element_is_char_rgb_tuple(self):
        grid = image_to_ascii(_make_image(), cols=10)
        for row in grid:
            for char, color in row:
                assert isinstance(char, str) and len(char) == 1
                assert isinstance(color, tuple) and len(color) == 3
                assert all(0 <= v <= 255 for v in color)

    def test_color_mode_green(self):
        grid = image_to_ascii(_make_image(), cols=10, color_mode="green")
        for row in grid:
            for _, color in row:
                assert color == (0, 255, 0)

    def test_color_mode_white(self):
        grid = image_to_ascii(_make_image(), cols=10, color_mode="white")
        for row in grid:
            for _, color in row:
                assert color == (255, 255, 255)

    def test_color_mode_original_reflects_source(self):
        img = _make_image(color=(200, 100, 50))
        grid = image_to_ascii(img, cols=10, color_mode="original")
        # All pixels in a solid image should share roughly the same colour
        for row in grid:
            for _, color in row:
                # Allow ±5 for LANCZOS rounding
                assert abs(color[0] - 200) <= 5
                assert abs(color[1] - 100) <= 5
                assert abs(color[2] - 50) <= 5

    def test_detailed_false_uses_short_ramp(self):
        grid = image_to_ascii(_make_image(), cols=10, detailed=False)
        short_set = set(ASCII_RAMP_SIMPLE)
        for row in grid:
            for char, _ in row:
                assert char in short_set

    def test_detailed_true_uses_long_ramp(self):
        # All long-ramp chars must be a superset of short-ramp chars
        long_set = set(ASCII_RAMP_DETAILED)
        grid = image_to_ascii(_make_image(), cols=10, detailed=True)
        for row in grid:
            for char, _ in row:
                assert char in long_set

    def test_pure_black_image_gives_densest_char(self):
        black = Image.new("RGB", (20, 20), (0, 0, 0))
        grid = image_to_ascii(black, cols=10, detailed=True)
        densest = ASCII_RAMP_DETAILED[0]  # '$'
        for row in grid:
            for char, _ in row:
                assert char == densest

    def test_pure_white_image_gives_space(self):
        white = Image.new("RGB", (20, 20), (255, 255, 255))
        grid = image_to_ascii(white, cols=10, detailed=True)
        lightest = ASCII_RAMP_DETAILED[-1]  # ' '
        for row in grid:
            for char, _ in row:
                assert char == lightest

    def test_accepts_rgba_image(self):
        rgba = Image.new("RGBA", (20, 20), (100, 150, 200, 128))
        # Should not raise
        grid = image_to_ascii(rgba, cols=10)
        assert len(grid) > 0
