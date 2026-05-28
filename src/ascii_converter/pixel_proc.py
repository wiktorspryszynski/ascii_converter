"""Pixel-art pipeline.

Scales an image (or each video frame) down to a target resolution, then
renders each pixel as a solid block.  Colour can be kept as-is or remapped
via a foreground / background pair.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Iterator

import imageio.v3 as iio
import numpy as np
from PIL import Image

from .colors import RGBTriple, apply_fg_bg


# ---------------------------------------------------------------------------
# Core pixel-art frame conversion
# ---------------------------------------------------------------------------


def frame_to_pixel(
    image: Image.Image,
    target_width: int = 64,
    pixel_size: int = 8,
    color_mode: str = "original",
    fg: RGBTriple = (255, 255, 255),
    bg: RGBTriple = (0, 0, 0),
) -> Image.Image:
    """Convert one PIL Image to a pixel-art PIL Image.

    Parameters
    ----------
    image:
        Source image (any PIL mode).
    target_width:
        Width in pixels of the *downscaled* representation.
        Height is derived from the original aspect ratio.
    pixel_size:
        Size (px) of each rendered block in the output image.
        ``pixel_size=1`` → output equals the downscaled size.
        ``pixel_size=8`` → each low-res pixel becomes an 8×8 block.
    color_mode:
        ``"original"`` — keep pixel colours.
        Anything else (``"green"``, ``"white"``, ``"custom"``, …) —
        remap luminance through *fg* / *bg*.
    fg:
        Foreground (bright) colour used when *color_mode* ≠ ``"original"``.
    bg:
        Background (dark) colour used when *color_mode* ≠ ``"original"``.

    Returns
    -------
    PIL.Image.Image
        Rendered pixel-art image in ``"RGB"`` mode.
    """
    rgb = image.convert("RGB")
    orig_w, orig_h = rgb.size

    target_height = max(1, round(target_width * orig_h / orig_w))

    # Downscale with nearest-neighbour to get the pixelated look
    small = rgb.resize((target_width, target_height), Image.NEAREST)
    arr = np.asarray(small, dtype=np.uint8)  # (H, W, 3)

    if color_mode != "original":
        arr = apply_fg_bg(arr, fg, bg)

    if pixel_size <= 1:
        return Image.fromarray(arr)

    # Upscale: each pixel → pixel_size × pixel_size block (nearest-neighbour)
    out_w = target_width * pixel_size
    out_h = target_height * pixel_size
    big = Image.fromarray(arr).resize((out_w, out_h), Image.NEAREST)
    return big


# ---------------------------------------------------------------------------
# Image file pipeline
# ---------------------------------------------------------------------------


def convert_pixel_image(
    input_path: str | Path,
    output_path: str | Path,
    target_width: int = 64,
    pixel_size: int = 8,
    color_mode: str = "original",
    fg: RGBTriple = (255, 255, 255),
    bg: RGBTriple = (0, 0, 0),
) -> Path:
    """Convert an image file to a pixel-art image file.

    Parameters
    ----------
    input_path:
        Source image (JPEG, PNG, BMP, WEBP, …).
    output_path:
        Destination image path.
    target_width:
        Width (px) of the downscaled grid.
    pixel_size:
        Render each low-res pixel as *pixel_size* × *pixel_size* block.
    color_mode:
        ``"original"`` or a named preset / ``"custom"`` for *fg*/*bg*.
    fg:
        Foreground colour (used when *color_mode* ≠ ``"original"``).
    bg:
        Background colour.

    Returns
    -------
    Path
        Resolved path of the saved file.
    """
    input_path = Path(input_path)
    output_path = Path(output_path)

    src = Image.open(input_path)
    out_img = frame_to_pixel(
        src,
        target_width=target_width,
        pixel_size=pixel_size,
        color_mode=color_mode,
        fg=fg,
        bg=bg,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(output_path)
    return output_path.resolve()


# ---------------------------------------------------------------------------
# Video file pipeline
# ---------------------------------------------------------------------------


def _iter_frames(video_path: Path, max_frames: int | None) -> Iterator[Image.Image]:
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
        yield Image.fromarray(frame)


def convert_pixel_video(
    input_path: str | Path,
    output_path: str | Path,
    target_width: int = 64,
    pixel_size: int = 8,
    color_mode: str = "original",
    fg: RGBTriple = (255, 255, 255),
    bg: RGBTriple = (0, 0, 0),
    fps: float = 10.0,
    max_frames: int | None = 300,
    progress: bool = True,
) -> Path:
    """Convert a video file to a pixel-art GIF.

    Parameters
    ----------
    input_path:
        Source video (MP4, AVI, MOV, MKV, …).
    output_path:
        Destination GIF path.
    target_width:
        Width (px) of the downscaled representation per frame.
    pixel_size:
        Render each low-res pixel as *pixel_size* × *pixel_size* block.
    color_mode:
        ``"original"`` or named preset / ``"custom"`` for *fg*/*bg*.
    fg:
        Foreground colour.
    bg:
        Background colour.
    fps:
        Output GIF frame rate.
    max_frames:
        Cap on frames processed.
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

    duration_ms = int(1000 / max(fps, 1))
    rendered: list[np.ndarray] = []

    for i, pil_frame in enumerate(_iter_frames(input_path, max_frames)):
        img = frame_to_pixel(
            pil_frame,
            target_width=target_width,
            pixel_size=pixel_size,
            color_mode=color_mode,
            fg=fg,
            bg=bg,
        )
        rendered.append(np.asarray(img))
        if progress:
            print(f"\r  frame {i + 1}", end="", flush=True)

    if progress:
        print()

    if not rendered:
        raise ValueError(f"No frames could be read from {input_path}")

    iio.imwrite(
        str(output_path),
        rendered,
        plugin="pillow",
        format="GIF",
        duration=duration_ms,
        loop=0,
    )
    return output_path.resolve()
