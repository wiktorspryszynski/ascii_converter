# ascii-converter — CLAUDE.md

Developer guide for AI-assisted work on this project.

---

## What this project does

Converts images (→ PNG) and videos (→ animated GIF) to ASCII art.
Three colour modes: `original` (pixel colours), `green` (Matrix), `white` (classic).

---

## Tech stack

| Layer | Library |
|---|---|
| Image I/O & rendering | [Pillow](https://python-pillow.org/) |
| Numerical ops | [NumPy](https://numpy.org/) |
| Video reading + GIF writing | [imageio v3](https://imageio.readthedocs.io/) + [PyAV](https://pyav.org/) |
| CLI | [Click](https://click.palletsprojects.com/) |
| Tests | pytest |
| Lint | ruff |

---

## Repository layout

```
src/ascii_converter/
  colors.py      — parse_hex_color(), apply_fg_bg(), PRESETS dict
  core.py        — image_to_ascii(): PIL Image → 2-D list of (char, RGB)
  renderer.py    — render_grid():   2-D list   → PIL Image
  image_proc.py  — convert_image(): file path  → file path  (ASCII)
  video_proc.py  — convert_video(): file path  → .gif       (ASCII)
  pixel_proc.py  — frame_to_pixel(), convert_pixel_image(), convert_pixel_video()
  cli.py         — Click group: `image`, `video`, `pixel` sub-commands
tests/           — pytest suite
examples/        — committed sample outputs
```

---

## Key design decisions

1. **`core.py` is pure** — takes a PIL Image, returns a plain Python list.
   No file I/O, no side effects.  Easy to unit-test and reuse programmatically.

2. **`renderer.py` is also pure** — takes the grid, returns a PIL Image.
   Font discovery falls through a platform-specific candidate list then
   falls back to Pillow's built-in bitmap font (always available).

3. **`colors.py` is shared** — both ASCII and pixel pipelines import colour
   utilities from here.  `apply_fg_bg()` does BT.601 luminance → lerp between
   bg (dark) and fg (bright), making the same `--color`/`--fg`/`--bg` flags
   work identically for both modes.

4. **`pixel_proc.py` is pure-PIL** — downscale with `Image.NEAREST`, optionally
   remap with `apply_fg_bg`, then upscale back with `Image.NEAREST`.
   No font rendering; each pixel becomes a solid colour block.

5. **`pixel` CLI command auto-detects image vs video** from the file extension.

6. **Character ramp direction**: index 0 = darkest character (`$`),
   last index = lightest (` `).  Bright pixels → sparse chars, dark pixels → dense chars.

7. **Aspect ratio correction** (ASCII only): characters are ~2× taller than wide.
   `rows = cols * (h/w) * 0.45` corrects for this so output isn't squashed.
   Pixel mode preserves the original aspect ratio exactly.

---

## Common tasks

### Add a new named colour preset

1. Add an entry to `PRESETS` in `colors.py`:  `"mycolor": ((R, G, B), (R, G, B))`.
2. Add the string to `_PIXEL_COLOR_CHOICES` in `cli.py` (pixel command uses all presets).
3. For ASCII mode, add to `_ASCII_COLOR_CHOICES` too and handle in `core.py`.

### Add a new ASCII colour mode

1. Add the literal to `ColorMode` in `core.py`.
2. Handle the new case in the `color_mode` branch of `image_to_ascii()`.
3. Add the option string to `_ASCII_COLOR_CHOICES` in `cli.py`.

### Change the default ASCII ramp

Edit `ASCII_RAMP_DETAILED` or `ASCII_RAMP_SIMPLE` in `core.py`.
Both are plain strings; index 0 is darkest, last char is lightest (space).

### Add a new output format (e.g. MP4)

Create `src/ascii_converter/video_mp4.py` mirroring `video_proc.py`.
Use `imageio.imwrite(..., plugin="pyav")` with `codec="libx264"`.

---

## Running the tool locally

```powershell
# From repo root, with venv active:
pip install -e .

ascii-converter image path\to\photo.jpg --color green
ascii-converter video path\to\clip.mp4 --color original --fps 12
```

---

## Testing

```powershell
pytest              # full suite
pytest -k test_core # single module
pytest --cov=ascii_converter --cov-report=term-missing
```

---

## Linting / type-checking

```powershell
ruff check src/
mypy src/
```
