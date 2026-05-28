"""Tests for ascii_converter.colors."""

import numpy as np
import pytest

from ascii_converter.colors import apply_fg_bg, parse_hex_color, PRESETS


class TestParseHexColor:
    def test_with_hash(self):
        assert parse_hex_color("#FF0000") == (255, 0, 0)

    def test_without_hash(self):
        assert parse_hex_color("00FF00") == (0, 255, 0)

    def test_lowercase(self):
        assert parse_hex_color("0000ff") == (0, 0, 255)

    def test_mixed_case(self):
        assert parse_hex_color("#aAbBcC") == (170, 187, 204)

    def test_invalid_raises(self):
        with pytest.raises(ValueError):
            parse_hex_color("ZZZ")

    def test_too_short_raises(self):
        with pytest.raises(ValueError):
            parse_hex_color("#FFF")

    def test_too_long_raises(self):
        with pytest.raises(ValueError):
            parse_hex_color("#FF000000")

    def test_strips_whitespace(self):
        assert parse_hex_color("  #FF0000  ") == (255, 0, 0)


class TestPresets:
    def test_green_preset_exists(self):
        assert "green" in PRESETS
        fg, bg = PRESETS["green"]
        assert fg == (0, 255, 0)
        assert bg == (0, 0, 0)

    def test_all_presets_have_fg_bg(self):
        for name, (fg, bg) in PRESETS.items():
            assert len(fg) == 3
            assert len(bg) == 3


class TestApplyFgBg:
    def _solid(self, color, size=4):
        return np.full((size, size, 3), color, dtype=np.uint8)

    def test_black_maps_to_bg(self):
        arr = self._solid((0, 0, 0))
        out = apply_fg_bg(arr, fg=(0, 255, 0), bg=(0, 0, 0))
        # Pure black → bg
        assert np.allclose(out, 0, atol=2)

    def test_white_maps_to_fg(self):
        arr = self._solid((255, 255, 255))
        out = apply_fg_bg(arr, fg=(255, 0, 0), bg=(0, 0, 0))
        # Pure white → fg (red)
        assert np.allclose(out[:, :, 0], 255, atol=2)
        assert np.allclose(out[:, :, 1], 0, atol=2)
        assert np.allclose(out[:, :, 2], 0, atol=2)

    def test_output_shape_preserved(self):
        arr = np.random.randint(0, 256, (10, 15, 3), dtype=np.uint8)
        out = apply_fg_bg(arr, fg=(0, 255, 0), bg=(0, 0, 0))
        assert out.shape == arr.shape

    def test_output_dtype_uint8(self):
        arr = np.random.randint(0, 256, (5, 5, 3), dtype=np.uint8)
        out = apply_fg_bg(arr, fg=(255, 128, 0), bg=(10, 20, 30))
        assert out.dtype == np.uint8

    def test_values_in_range(self):
        arr = np.random.randint(0, 256, (8, 8, 3), dtype=np.uint8)
        out = apply_fg_bg(arr, fg=(200, 100, 50), bg=(10, 20, 30))
        assert out.min() >= 0
        assert out.max() <= 255
