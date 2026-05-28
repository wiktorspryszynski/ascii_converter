"""Command-line interface for ascii-converter."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from . import __version__
from .colors import PRESETS, RGBTriple, parse_hex_color
from .core import ColorMode
from .image_proc import convert_image
from .pixel_proc import convert_pixel_image, convert_pixel_video
from .video_proc import convert_video

# ---------------------------------------------------------------------------
# Shared option factories
# ---------------------------------------------------------------------------

_ASCII_COLOR_CHOICES = click.Choice(["original", "green", "white"], case_sensitive=False)
_PIXEL_COLOR_CHOICES = click.Choice(
    ["original", "green", "white", "amber", "cyan", "red", "blue", "custom"],
    case_sensitive=False,
)


def _color_opt(default: str, choices=_ASCII_COLOR_CHOICES):
    return click.option(
        "--color",
        "-c",
        type=choices,
        default=default,
        show_default=True,
        help=(
            "Colour preset. 'original' keeps pixel colours; "
            "others remap luminance through a foreground/background pair. "
            "Use 'custom' with --fg / --bg for arbitrary colours."
        ),
    )


def _cols_opt(default: int):
    return click.option(
        "--cols",
        "-w",
        type=click.IntRange(10, 400),
        default=default,
        show_default=True,
        help="Number of ASCII columns in the output.",
    )


def _font_size_opt(default: int):
    return click.option(
        "--font-size",
        "-f",
        type=click.IntRange(6, 48),
        default=default,
        show_default=True,
        help="Font size (pt) used when rendering the output image.",
    )


def _detailed_opt():
    return click.option(
        "--simple",
        "detailed",
        is_flag=True,
        default=True,
        flag_value=False,
        help="Use the short 10-char ramp instead of the full 70-char ramp.",
    )


def _fg_opt():
    return click.option(
        "--fg",
        default=None,
        metavar="HEX",
        help="Foreground colour as hex, e.g. 'FF0000' or '#FF0000'. "
             "Overrides the --color preset (used when --color != original).",
    )


def _bg_opt():
    return click.option(
        "--bg",
        default=None,
        metavar="HEX",
        help="Background colour as hex, e.g. '000000'. "
             "Overrides the --color preset (used when --color != original).",
    )


# ---------------------------------------------------------------------------
# Helper: resolve fg/bg from --color preset + optional --fg / --bg overrides
# ---------------------------------------------------------------------------


def _resolve_colors(
    color: str,
    fg_hex: str | None,
    bg_hex: str | None,
) -> tuple[str, RGBTriple, RGBTriple]:
    """Return (effective_color_mode, fg_rgb, bg_rgb).

    * If *color* == ``"original"``, fg/bg are ignored.
    * Otherwise the preset sets defaults; ``--fg`` / ``--bg`` override them.
    * Providing ``--fg`` or ``--bg`` implicitly switches to ``"custom"`` mode
      even if *color* is a named preset.
    """
    if color == "original":
        return "original", (255, 255, 255), (0, 0, 0)

    # Start from preset defaults
    if color in PRESETS:
        default_fg, default_bg = PRESETS[color]
    else:
        # "custom" — user must supply --fg / --bg
        default_fg, default_bg = (255, 255, 255), (0, 0, 0)

    fg: RGBTriple = parse_hex_color(fg_hex) if fg_hex else default_fg
    bg: RGBTriple = parse_hex_color(bg_hex) if bg_hex else default_bg

    return color, fg, bg


# ---------------------------------------------------------------------------
# Root group
# ---------------------------------------------------------------------------


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, prog_name="ascii-converter")
def cli() -> None:
    """Convert images and videos to ASCII art or pixel art.

    \b
    Commands
    --------
      image   Image  -> ASCII-art PNG
      video   Video  -> ASCII-art GIF
      pixel   Image or video -> pixel-art PNG / GIF

    \b
    Examples
    --------
      ascii-converter image photo.jpg --color green --cols 100
      ascii-converter video clip.mp4 --fps 12
      ascii-converter pixel photo.jpg --width 64 --pixel-size 8 --color green
      ascii-converter pixel photo.jpg --width 48 --fg FF6600 --bg 001122
      ascii-converter pixel clip.mp4 out.gif --width 80 --color original
    """


# ---------------------------------------------------------------------------
# `image` sub-command
# ---------------------------------------------------------------------------


@cli.command("image")
@click.argument("input_path", metavar="INPUT", type=click.Path(exists=True, dir_okay=False))
@click.argument("output_path", metavar="OUTPUT", default="", required=False)
@_cols_opt(120)
@_color_opt("original", _ASCII_COLOR_CHOICES)
@_font_size_opt(12)
@_detailed_opt()
def image_cmd(
    input_path: str,
    output_path: str,
    cols: int,
    color: str,
    font_size: int,
    detailed: bool,
) -> None:
    """Convert an IMAGE file to an ASCII-art PNG.

    \b
    INPUT   Source image (JPEG, PNG, BMP, WEBP, ...)
    OUTPUT  Output PNG  [default: <input>_ascii.png]
    """
    src = Path(input_path)
    if not output_path:
        output_path = str(src.with_name(src.stem + "_ascii.png"))

    click.echo(f"Converting image: {src.name}")
    click.echo(f"  cols={cols}  color={color}  font={font_size}pt  detailed={detailed}")

    out = convert_image(
        input_path=src,
        output_path=output_path,
        cols=cols,
        color_mode=color,  # type: ignore[arg-type]
        detailed=detailed,
        font_size=font_size,
    )
    click.secho(f"[OK] Saved -> {out}", fg="green")


# ---------------------------------------------------------------------------
# `video` sub-command
# ---------------------------------------------------------------------------


@cli.command("video")
@click.argument("input_path", metavar="INPUT", type=click.Path(exists=True, dir_okay=False))
@click.argument("output_path", metavar="OUTPUT", default="", required=False)
@_cols_opt(80)
@_color_opt("green", _ASCII_COLOR_CHOICES)
@_font_size_opt(10)
@_detailed_opt()
@click.option(
    "--fps",
    type=click.FloatRange(1, 60),
    default=10.0,
    show_default=True,
    help="Frames per second of the output GIF.",
)
@click.option(
    "--max-frames",
    type=click.IntRange(1, 9999),
    default=300,
    show_default=True,
    help="Maximum number of source frames to process.",
)
def video_cmd(
    input_path: str,
    output_path: str,
    cols: int,
    color: str,
    font_size: int,
    detailed: bool,
    fps: float,
    max_frames: int,
) -> None:
    """Convert a VIDEO file to an ASCII-art GIF.

    \b
    INPUT   Source video (MP4, AVI, MOV, MKV, ...)
    OUTPUT  Output GIF  [default: <input>_ascii.gif]
    """
    src = Path(input_path)
    if not output_path:
        output_path = str(src.with_name(src.stem + "_ascii.gif"))

    click.echo(f"Converting video: {src.name}")
    click.echo(
        f"  cols={cols}  color={color}  font={font_size}pt  "
        f"fps={fps}  max_frames={max_frames}  detailed={detailed}"
    )

    try:
        out = convert_video(
            input_path=src,
            output_path=output_path,
            cols=cols,
            color_mode=color,  # type: ignore[arg-type]
            detailed=detailed,
            font_size=font_size,
            fps=fps,
            max_frames=max_frames,
            progress=True,
        )
    except Exception as exc:
        click.secho(f"[ERROR] {exc}", fg="red", err=True)
        sys.exit(1)

    click.secho(f"[OK] Saved -> {out}", fg="green")


# ---------------------------------------------------------------------------
# `pixel` sub-command  (auto-detects image vs video from extension)
# ---------------------------------------------------------------------------

_VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv", ".wmv", ".m4v"}
_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff", ".tif", ".gif"}


@cli.command("pixel")
@click.argument("input_path", metavar="INPUT", type=click.Path(exists=True, dir_okay=False))
@click.argument("output_path", metavar="OUTPUT", default="", required=False)
@click.option(
    "--width",
    "-W",
    "target_width",
    type=click.IntRange(4, 2000),
    default=64,
    show_default=True,
    help="Width (px) to scale the image DOWN to before rendering blocks.",
)
@click.option(
    "--pixel-size",
    "-p",
    type=click.IntRange(1, 64),
    default=8,
    show_default=True,
    help=(
        "Size (px) of each rendered block in the OUTPUT image. "
        "1 = no upscaling (output equals the downscaled resolution). "
        "8 = each low-res pixel becomes an 8x8 block."
    ),
)
@_color_opt("original", _PIXEL_COLOR_CHOICES)
@_fg_opt()
@_bg_opt()
@click.option(
    "--fps",
    type=click.FloatRange(1, 60),
    default=10.0,
    show_default=True,
    help="Output GIF fps (video inputs only).",
)
@click.option(
    "--max-frames",
    type=click.IntRange(1, 9999),
    default=300,
    show_default=True,
    help="Cap on source frames processed (video inputs only).",
)
def pixel_cmd(
    input_path: str,
    output_path: str,
    target_width: int,
    pixel_size: int,
    color: str,
    fg: str | None,
    bg: str | None,
    fps: float,
    max_frames: int,
) -> None:
    """Convert an IMAGE or VIDEO to pixel art.

    Scales the input down to --width pixels wide, then renders each
    low-res pixel as a solid block of --pixel-size x --pixel-size pixels.

    \b
    INPUT   Source image or video
    OUTPUT  Output PNG (images) or GIF (videos)  [default: <input>_pixel.*]

    \b
    Colour options
    --------------
    --color original   Keep each pixel's real colour (default).
    --color green      Matrix green-on-black (luminance-mapped).
    --color amber      Amber terminal look.
    --color custom     Use --fg and --bg to set any two hex colours.
    --fg / --bg        Override any preset's foreground / background.

    \b
    Examples
    --------
      ascii-converter pixel photo.jpg --width 64 --pixel-size 8
      ascii-converter pixel photo.jpg --width 48 --color green
      ascii-converter pixel photo.jpg out.png --fg FF6600 --bg 001122
      ascii-converter pixel clip.mp4 --width 80 --color original --fps 12
    """
    src = Path(input_path)
    ext = src.suffix.lower()

    # Validate --fg / --bg hex values early so errors are clear
    try:
        color_mode, fg_rgb, bg_rgb = _resolve_colors(color, fg, bg)
    except ValueError as exc:
        raise click.BadParameter(str(exc)) from exc

    if color == "custom" and fg is None and bg is None:
        raise click.UsageError(
            "--color custom requires at least one of --fg or --bg to be set."
        )

    is_video = ext in _VIDEO_EXTS

    if not output_path:
        suffix = "_pixel.gif" if is_video else "_pixel.png"
        output_path = str(src.with_name(src.stem + suffix))

    fg_hex = f"#{fg_rgb[0]:02X}{fg_rgb[1]:02X}{fg_rgb[2]:02X}"
    bg_hex = f"#{bg_rgb[0]:02X}{bg_rgb[1]:02X}{bg_rgb[2]:02X}"

    click.echo(f"Converting {'video' if is_video else 'image'}: {src.name}")
    click.echo(
        f"  width={target_width}px  block={pixel_size}px  "
        f"color={color_mode}  fg={fg_hex}  bg={bg_hex}"
    )

    try:
        if is_video:
            click.echo(f"  fps={fps}  max_frames={max_frames}")
            out = convert_pixel_video(
                input_path=src,
                output_path=output_path,
                target_width=target_width,
                pixel_size=pixel_size,
                color_mode=color_mode,
                fg=fg_rgb,
                bg=bg_rgb,
                fps=fps,
                max_frames=max_frames,
                progress=True,
            )
        else:
            out = convert_pixel_image(
                input_path=src,
                output_path=output_path,
                target_width=target_width,
                pixel_size=pixel_size,
                color_mode=color_mode,
                fg=fg_rgb,
                bg=bg_rgb,
            )
    except Exception as exc:
        click.secho(f"[ERROR] {exc}", fg="red", err=True)
        sys.exit(1)

    click.secho(f"[OK] Saved -> {out}", fg="green")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
