"""CLI smoke tests using Click's test runner."""

import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner
from PIL import Image

from ascii_converter.cli import cli


@pytest.fixture()
def tmp_image(tmp_path: Path) -> Path:
    img = Image.new("RGB", (60, 40), (120, 80, 200))
    p = tmp_path / "test_input.png"
    img.save(p)
    return p


class TestCLI:
    def test_version(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-h"])
        assert result.exit_code == 0
        assert "image" in result.output
        assert "video" in result.output

    def test_image_default_output(self, tmp_image: Path, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path):
            result = runner.invoke(
                cli,
                ["image", str(tmp_image), "--cols", "20", "--color", "green"],
            )
        assert result.exit_code == 0, result.output
        assert "Saved" in result.output

    def test_image_explicit_output(self, tmp_image: Path, tmp_path: Path):
        out = tmp_path / "out.png"
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["image", str(tmp_image), str(out), "--cols", "20"],
        )
        assert result.exit_code == 0, result.output
        assert out.exists()
        # Verify it's a valid image
        img = Image.open(out)
        assert img.size[0] > 0

    def test_image_color_modes(self, tmp_image: Path, tmp_path: Path):
        runner = CliRunner()
        for mode in ("original", "green", "white"):
            out = tmp_path / f"out_{mode}.png"
            result = runner.invoke(
                cli,
                ["image", str(tmp_image), str(out), "--cols", "15", "--color", mode],
            )
            assert result.exit_code == 0, f"mode={mode}: {result.output}"
            assert out.exists()

    def test_image_simple_flag(self, tmp_image: Path, tmp_path: Path):
        out = tmp_path / "out_simple.png"
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["image", str(tmp_image), str(out), "--cols", "15", "--simple"],
        )
        assert result.exit_code == 0, result.output

    def test_image_nonexistent_input(self, tmp_path: Path):
        runner = CliRunner()
        result = runner.invoke(cli, ["image", str(tmp_path / "nope.jpg")])
        assert result.exit_code != 0

    def test_image_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["image", "-h"])
        assert result.exit_code == 0
        assert "--cols" in result.output
        assert "--color" in result.output

    def test_video_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["video", "-h"])
        assert result.exit_code == 0
        assert "--fps" in result.output
        assert "--max-frames" in result.output
