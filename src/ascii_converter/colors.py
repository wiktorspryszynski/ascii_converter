"""Shared colour utilities used by both ASCII and pixel pipelines."""

from __future__ import annotations

import re

import numpy as np

# ---------------------------------------------------------------------------
# Colour presets
# ---------------------------------------------------------------------------

PRESETS: dict[str, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    #         foreground          background
    "green":  ((0, 255, 0),       (0, 0, 0)),
    "white":  ((255, 255, 255),   (0, 0, 0)),
    "amber":  ((255, 176, 0),     (0, 0, 0)),
    "cyan":   ((0, 255, 255),     (0, 0, 0)),
    "red":    ((255, 50, 50),     (0, 0, 0)),
    "blue":   ((100, 149, 237),   (0, 0, 0)),
}

RGBTriple = tuple[int, int, int]

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


def parse_hex_color(value: str) -> RGBTriple:
    """Parse ``"#RRGGBB"`` or ``"RRGGBB"`` → ``(R, G, B)``."""
    m = _HEX_RE.match(value.strip())
    if not m:
        raise ValueError(
            f"Invalid colour {value!r}. Expected hex like '#FF0000' or 'FF0000'."
        )
    h = m.group(1)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# ---------------------------------------------------------------------------
# Luminance-based colour mapping
# ---------------------------------------------------------------------------


def apply_fg_bg(
    arr: np.ndarray,
    fg: RGBTriple,
    bg: RGBTriple,
) -> np.ndarray:
    """Remap an RGB image array so dark pixels → *bg* and bright pixels → *fg*.

    Parameters
    ----------
    arr:
        ``(H, W, 3)`` uint8 numpy array.
    fg:
        Foreground colour (bright areas).
    bg:
        Background colour (dark areas).

    Returns
    -------
    numpy.ndarray
        ``(H, W, 3)`` uint8 array with luminance-mapped colours.
    """
    arr_f = arr.astype(np.float32)
    # BT.601 luminance, normalised to [0, 1]
    luma = (
        0.299 * arr_f[:, :, 0]
        + 0.587 * arr_f[:, :, 1]
        + 0.114 * arr_f[:, :, 2]
    ) / 255.0  # shape (H, W)

    # Lerp: out = bg + luma * (fg - bg)
    out = np.empty_like(arr_f)
    for ch in range(3):
        out[:, :, ch] = bg[ch] + luma * (fg[ch] - bg[ch])

    return np.clip(out, 0, 255).astype(np.uint8)
