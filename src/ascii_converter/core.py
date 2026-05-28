"""Core ASCII conversion logic.

Converts a PIL Image into a 2-D grid of (char, RGB) tuples.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from PIL import Image

# ---------------------------------------------------------------------------
# Character ramps (ordered darkest → lightest so bright pixels → sparse chars)
# ---------------------------------------------------------------------------

ASCII_RAMP_DETAILED = (
    r'$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\|()1{}[]?-_+~<>i!lI;:,"^`\'. '
)
ASCII_RAMP_SIMPLE = "@%#*+=-:. "

ColorMode = Literal["original", "green", "white"]

# Monospace character aspect ratio correction:
# terminal/bitmap chars are roughly 2× taller than wide, so we halve row count.
CHAR_ASPECT = 0.45


def image_to_ascii(
    image: Image.Image,
    cols: int = 100,
    color_mode: ColorMode = "original",
    detailed: bool = True,
) -> list[list[tuple[str, tuple[int, int, int]]]]:
    """Convert a PIL Image to a 2-D grid of ``(char, RGB)`` tuples.

    Parameters
    ----------
    image:
        Source image (any mode; converted to RGB internally).
    cols:
        Number of ASCII columns in the output.
    color_mode:
        ``"original"`` — each char inherits the pixel's colour.
        ``"green"``    — Matrix-style green (0, 255, 0) on black.
        ``"white"``    — White chars on black background.
    detailed:
        Use the long 70-character ramp for finer tonal gradation.

    Returns
    -------
    list[list[tuple[str, tuple[int, int, int]]]]
        Outer list = rows, inner list = cols, each element = (char, RGB).
    """
    ramp = ASCII_RAMP_DETAILED if detailed else ASCII_RAMP_SIMPLE
    n = len(ramp) - 1

    img_rgb = image.convert("RGB")
    orig_w, orig_h = img_rgb.size
    rows = max(1, int(cols * (orig_h / orig_w) * CHAR_ASPECT))

    small = img_rgb.resize((cols, rows), Image.LANCZOS)
    arr = np.asarray(small, dtype=np.float32)  # (rows, cols, 3)

    # BT.601 luminance
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    indices = np.clip((luma / 255.0 * n).astype(np.int32), 0, n)

    arr_u8 = arr.astype(np.uint8)

    if color_mode == "green":
        fixed_color: tuple[int, int, int] = (0, 255, 0)
    elif color_mode == "white":
        fixed_color = (255, 255, 255)
    else:
        fixed_color = (0, 0, 0)  # placeholder; overridden per-pixel below

    grid: list[list[tuple[str, tuple[int, int, int]]]] = []
    for r in range(rows):
        row: list[tuple[str, tuple[int, int, int]]] = []
        for c in range(cols):
            char = ramp[indices[r, c]]
            if color_mode == "original":
                color = (int(arr_u8[r, c, 0]), int(arr_u8[r, c, 1]), int(arr_u8[r, c, 2]))
            else:
                color = fixed_color
            row.append((char, color))
        grid.append(row)

    return grid
