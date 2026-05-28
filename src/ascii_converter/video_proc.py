"""Video → ASCII-art GIF pipeline."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Iterator

import imageio.v3 as iio
import numpy as np
from PIL import Image

from .core import ColorMode, image_to_ascii
from .renderer import render_grid


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _iter_frames(video_path: Path, max_frames: int | None) -> Iterator[Image.Image]:
    """Yield PIL Images for each selected frame of a video file."""
    props = iio.improps(str(video_path), plugin="pyav")
    total = props.n_images if props.n_images and props.n_images > 0 else None

    step = 1
    if max_frames and total and total > max_frames:
        step = math.ceil(total / max_frames)

    for idx, frame in enumerate(iio.imiter(str(video_path), plugin="pyav")):
        if idx % step != 0:
            continue
        if max_frames is not None and (idx // step) >= max_frames:
            break
        # frame is (H, W, C) uint8 numpy array
        yield Image.fromarray(frame)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def convert_video(
    input_path: str | Path,
    output_path: str | Path,
    cols: int = 80,
    color_mode: ColorMode = "green",
    detailed: bool = True,
    font_size: int = 10,
    fps: float = 10.0,
    max_frames: int | None = 300,
    progress: bool = True,
) -> Path:
    """Convert a video file to an ASCII-art GIF.

    Parameters
    ----------
    input_path:
        Source video (MP4, AVI, MOV, MKV, …).
    output_path:
        Destination GIF path.
    cols:
        Number of ASCII columns per frame.
    color_mode:
        ``"original"`` | ``"green"`` | ``"white"``.
    detailed:
        Use the full 70-character ramp.
    font_size:
        Font size (pt) for rendered frames.
    fps:
        Frames-per-second of the output GIF.
    max_frames:
        Cap on the number of frames to process (avoids huge GIFs).
        ``None`` = no limit.
    progress:
        Print a progress indicator to stdout.

    Returns
    -------
    Path
        Resolved path of the saved GIF.
    """
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    bg = (0, 0, 0)
    duration_ms = int(1000 / max(fps, 1))

    rendered_frames: list[np.ndarray] = []

    for i, pil_frame in enumerate(_iter_frames(input_path, max_frames)):
        grid = image_to_ascii(pil_frame, cols=cols, color_mode=color_mode, detailed=detailed)
        img = render_grid(grid, font_size=font_size, bg_color=bg)
        rendered_frames.append(np.asarray(img))

        if progress:
            print(f"\r  frame {i + 1}", end="", flush=True)

    if progress:
        print()  # newline after progress

    if not rendered_frames:
        raise ValueError(f"No frames could be read from {input_path}")

    iio.imwrite(
        str(output_path),
        rendered_frames,
        plugin="pillow",
        format="GIF",
        duration=duration_ms,
        loop=0,
    )

    return output_path.resolve()
