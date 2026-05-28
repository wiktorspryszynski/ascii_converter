"""Tests for ascii_converter.pixel_proc and the pixel CLI command."""

import tempfile
from pathlib import Path

import numpy as np
import pytest
from click.testing import CliRunner
from PIL import Image

from ascii_converter.cli import cli
from ascii_converter.pixel_proc import frame_to_pixel, convert_pixel_image


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def solid_image() -> Image.Image:
    return Image.new("RGB", (160, 90), (80, 160, 240))


@pytest.fixture()
def tmp_image(tmp_path: Path) -> Path:
    img = Image.new("RGB", (160, 90), (80, 160, 240))
    p = tmp_path / "input.png"
    img.save(p)
    return p


# ---------------------------------------------------------------------------
# frame_to_pixel
# ---------------------------------------------------------------------------


class TestFrameToPixel:
    def test_returns_pil_image(self, solid_image):
        out = frame_to_pixel(solid_image)
        assert isinstance(out, Image.Image)

    def test_output_mode_rgb(self, solid_image):
        out = frame_to_pixel(solid_image)
        assert out.mode == "RGB"

    def test_output_size_matches_target_times_block(self, solid_image):
        out = frame_to_pixel(solid_image, target_width=32, pixel_size=4)
        # height = round(32 * 90/160) = 18;  output = 32*4 x 18*4
        assert out.width == 32 * 4
        assert out.height == 18 * 4

    def test_pixel_size_1_gives_downscaled_size(self, solid_image):
        out = frame_to_pixel(solid_image, target_width=40, pixel_size=1)
        assert out.width == 40

    def test_color_mode_original_preserves_hue(self, solid_image):
        out = frame_to_pixel(solid_image, target_width=8, pixel_size=1, color_mode="original")
        arr = np.array(out)
        # Image is uniform blue-ish; blue channel should dominate
        assert arr[:, :, 2].mean() > arr[:, :, 0].mean()

    def test_color_mode_green_produces_green_channel(self):
        white = Image.new("RGB", (20, 20), (255, 255, 255))
        out = frame_to_pixel(
            white, target_width=8, pixel_size=1,
            color_mode="green", fg=(0, 255, 0), bg=(0, 0, 0),
        )
        arr = np.array(out)
        # Bright image → should be close to fg=(0,255,0)
        assert arr[:, :, 1].mean() > 200  # green channel high
        assert arr[:, :, 0].mean() < 10   # red channel low

    def test_black_image_maps_to_bg(self):
        black = Image.new("RGB", (20, 20), (0, 0, 0))
        bg = (255, 0, 255)
        out = frame_to_pixel(
            black, target_width=8, pixel_size=1,
            color_mode="custom", fg=(0, 255, 0), bg=bg,
        )
        arr = np.array(out)
        assert np.allclose(arr[:, :, 0], 255, atol=5)
        assert np.allclose(arr[:, :, 2], 255, atol=5)

    def test_accepts_rgba(self):
        img = Image.new("RGBA", (40, 40), (100, 150, 200, 128))
        out = frame_to_pixel(img, target_width=8, pixel_size=2)
        assert isinstance(out, Image.Image)

    def test_blocks_are_uniform(self):
        """With pixel_size=4, each 4×4 block of output pixels must be identical."""
        src = Image.new("RGB", (40, 40), (200, 100, 50))
        out = frame_to_pixel(src, target_width=10, pixel_size=4, color_mode="original")
        arr = np.array(out)
        # Check that every pixel in a 4×4 block equals the block's top-left pixel
        for row in range(0, arr.shape[0], 4):
            for col in range(0, arr.shape[1], 4):
                block = arr[row:row+4, col:col+4]  # (4, 4, 3)
                assert np.all(block == block[0, 0]), "block is not uniform"


# ---------------------------------------------------------------------------
# convert_pixel_image
# ---------------------------------------------------------------------------


class TestConvertPixelImage:
    def test_creates_output_file(self, tmp_image, tmp_path):
        out = tmp_path / "out.png"
        result = convert_pixel_image(tmp_image, out, target_width=32, pixel_size=4)
        assert result.exists()

    def test_output_is_valid_image(self, tmp_image, tmp_path):
        out = tmp_path / "out.png"
        convert_pixel_image(tmp_image, out, target_width=32, pixel_size=4)
        img = Image.open(out)
        assert img.size[0] > 0

    def test_returns_resolved_path(self, tmp_image, tmp_path):
        out = tmp_path / "out.png"
        result = convert_pixel_image(tmp_image, out)
        assert result.is_absolute()

    def test_creates_parent_dirs(self, tmp_image, tmp_path):
        out = tmp_path / "sub" / "dir" / "out.png"
        convert_pixel_image(tmp_image, out, target_width=16, pixel_size=2)
        assert out.exists()


# ---------------------------------------------------------------------------
# CLI: pixel command
# ---------------------------------------------------------------------------


class TestPixelCLI:
    def test_pixel_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["pixel", "-h"])
        assert result.exit_code == 0
        assert "--width" in result.output
        assert "--pixel-size" in result.output
        assert "--fg" in result.output
        assert "--bg" in result.output

    def test_pixel_image_default_output(self, tmp_image, tmp_path):
        runner = CliRunner()
        result = runner.invoke(
            cli, ["pixel", str(tmp_image), "--width", "32", "--pixel-size", "4"]
        )
        assert result.exit_code == 0, result.output
        assert "Saved" in result.output

    def test_pixel_image_explicit_output(self, tmp_image, tmp_path):
        out = tmp_path / "out_pixel.png"
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["pixel", str(tmp_image), str(out), "--width", "32", "--pixel-size", "4"],
        )
        assert result.exit_code == 0, result.output
        assert out.exists()

    def test_pixel_color_original(self, tmp_image, tmp_path):
        out = tmp_path / "original.png"
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["pixel", str(tmp_image), str(out), "--width", "16", "--color", "original"],
        )
        assert result.exit_code == 0, result.output

    def test_pixel_color_green(self, tmp_image, tmp_path):
        out = tmp_path / "green.png"
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["pixel", str(tmp_image), str(out), "--width", "16", "--color", "green"],
        )
        assert result.exit_code == 0, result.output
        img = Image.open(out)
        arr = np.array(img)
        assert arr[:, :, 1].mean() > arr[:, :, 0].mean()  # green channel dominates

    def test_pixel_custom_fg_bg(self, tmp_image, tmp_path):
        out = tmp_path / "custom.png"
        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "pixel", str(tmp_image), str(out),
                "--width", "16",
                "--fg", "FF0000",
                "--bg", "0000FF",
            ],
        )
        assert result.exit_code == 0, result.output

    def test_pixel_custom_with_hash_prefix(self, tmp_image, tmp_path):
        out = tmp_path / "custom_hash.png"
        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "pixel", str(tmp_image), str(out),
                "--width", "16",
                "--fg", "#AABBCC",
                "--bg", "#001122",
            ],
        )
        assert result.exit_code == 0, result.output

    def test_pixel_amber_preset(self, tmp_image, tmp_path):
        out = tmp_path / "amber.png"
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["pixel", str(tmp_image), str(out), "--width", "16", "--color", "amber"],
        )
        assert result.exit_code == 0, result.output

    def test_pixel_invalid_hex_exits_nonzero(self, tmp_image, tmp_path):
        out = tmp_path / "bad.png"
        runner = CliRunner()
        # --fg is only validated when --color != original; use green to trigger parsing
        result = runner.invoke(
            cli,
            ["pixel", str(tmp_image), str(out), "--width", "16",
             "--color", "green", "--fg", "ZZZZZZ"],
        )
        assert result.exit_code != 0

    def test_pixel_custom_no_fg_bg_exits_nonzero(self, tmp_image, tmp_path):
        out = tmp_path / "bad.png"
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["pixel", str(tmp_image), str(out), "--width", "16", "--color", "custom"],
        )
        assert result.exit_code != 0

    def test_pixel_nonexistent_input(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["pixel", str(tmp_path / "nope.jpg")])
        assert result.exit_code != 0
