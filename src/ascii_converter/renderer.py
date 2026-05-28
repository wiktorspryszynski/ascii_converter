"""Render an ASCII grid (list of (char, RGB) rows) to a PIL Image."""

from __future__ import annotations

from pathlib import Path
from typing import Union

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Font discovery — preference order (monospace fonts across common OSes)
# ---------------------------------------------------------------------------

_FONT_CANDIDATES: list[str] = [
    # Windows
    "C:/Windows/Fonts/consola.ttf",   # Consolas
    "C:/Windows/Fonts/cour.ttf",      # Courier New
    "C:/Windows/Fonts/lucon.ttf",     # Lucida Console
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeMono.ttf",
    # macOS
    "/System/Library/Fonts/Menlo.ttc",
    "/Library/Fonts/Courier New.ttf",
]

_font_cache: dict[int, Union[ImageFont.FreeTypeFont, ImageFont.ImageFont]] = {}


def _load_font(size: int) -> Union[ImageFont.FreeTypeFont, ImageFont.ImageFont]:
    if size in _font_cache:
        return _font_cache[size]

    font: Union[ImageFont.FreeTypeFont, ImageFont.ImageFont, None] = None
    for path in _FONT_CANDIDATES:
        try:
            font = ImageFont.truetype(path, size)
            break
        except (IOError, OSError):
            continue

    if font is None:
        font = ImageFont.load_default()

    _font_cache[size] = font
    return font


def _cell_size(
    font: Union[ImageFont.FreeTypeFont, ImageFont.ImageFont],
) -> tuple[int, int]:
    """Return (cell_width, cell_height) for a single monospace character."""
    if isinstance(font, ImageFont.ImageFont):
        # Pillow's built-in bitmap font is 8 px wide × 13 px tall
        return 6, 13

    # Use getbbox for a reference character
    bbox = font.getbbox("M")
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    # Add a little line spacing
    return w, int(h * 1.15)


def render_grid(
    grid: list[list[tuple[str, tuple[int, int, int]]]],
    font_size: int = 12,
    bg_color: tuple[int, int, int] = (0, 0, 0),
    padding: int = 6,
) -> Image.Image:
    """Render a 2-D ``(char, RGB)`` grid to a ``PIL.Image``.

    Parameters
    ----------
    grid:
        Output of :func:`ascii_converter.core.image_to_ascii`.
    font_size:
        Point size for the monospace font.
    bg_color:
        Background fill colour (default black).
    padding:
        Extra pixels around the text block.

    Returns
    -------
    PIL.Image.Image
        Rendered image in ``"RGB"`` mode.
    """
    if not grid:
        return Image.new("RGB", (1, 1), bg_color)

    font = _load_font(font_size)
    cw, ch = _cell_size(font)

    rows = len(grid)
    cols = max(len(row) for row in grid)

    img_w = cols * cw + 2 * padding
    img_h = rows * ch + 2 * padding

    img = Image.new("RGB", (img_w, img_h), bg_color)
    draw = ImageDraw.Draw(img)

    for r, row in enumerate(grid):
        y = padding + r * ch
        for c, (char, color) in enumerate(row):
            x = padding + c * cw
            draw.text((x, y), char, fill=color, font=font)

    return img
