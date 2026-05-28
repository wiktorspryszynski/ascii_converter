"""Image → ASCII-art image pipeline."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from .core import ColorMode, image_to_ascii
from .renderer import render_grid


def convert_image(
    input_path: str | Path,
    output_path: str | Path,
    cols: int = 120,
    color_mode: ColorMode = "original",
    detailed: bool = True,
    font_size: int = 12,
) -> Path:
    """Convert an image file to an ASCII-art image file.

    Parameters
    ----------
    input_path:
        Source image (JPEG, PNG, BMP, WEBP, …).
    output_path:
        Destination image path.  Extension determines format (PNG recommended).
    cols:
        Number of ASCII columns.
    color_mode:
        ``"original"`` | ``"green"`` | ``"white"``.
    detailed:
        Use the full 70-character ramp for finer detail.
    font_size:
        Font size (pt) used when rendering the output image.

    Returns
    -------
    Path
        Resolved path of the saved file.
    """
    input_path = Path(input_path)
    output_path = Path(output_path)

    src = Image.open(input_path)
    grid = image_to_ascii(src, cols=cols, color_mode=color_mode, detailed=detailed)

    bg = (0, 0, 0)  # black background for all modes
    img = render_grid(grid, font_size=font_size, bg_color=bg)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)
    return output_path.resolve()
