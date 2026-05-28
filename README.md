# ascii-converter

> Turn any image or video into ASCII art or pixel art — full colour, Matrix green, or any custom palette.

```
ascii-converter image photo.jpg output.png --color green --cols 100
ascii-converter video clip.mp4  output.gif --color original --fps 12
ascii-converter pixel photo.jpg output.png --width 64 --pixel-size 8 --color green
ascii-converter pixel photo.jpg output.png --width 48 --fg FF6600 --bg 001122
```

---

## Features

| | Images | Videos |
|---|---|---|
| Input formats | JPEG, PNG, BMP, WEBP, TIFF, … | MP4, AVI, MOV, MKV, WEBM, … |
| ASCII output | PNG rendered with monospace font | Animated GIF |
| Pixel output | PNG with solid colour blocks | Animated GIF |
| Colour modes | `original` · `green` · `white` · `amber` · `cyan` · `red` · `blue` · `custom` | same |
| Custom colours | `--fg`/`--bg` hex for any foreground + background | same |

---

## Installation

### 1. Clone & create a virtual environment

```bash
git clone https://github.com/you/ascii-converter.git
cd ascii-converter

python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate
```

### 2. Install

```bash
# Editable install (development)
pip install -e ".[dev]"

# Or just runtime deps
pip install -e .
```

> **FFmpeg note** — video reading uses [PyAV](https://pyav.org/) which ships its own FFmpeg binaries via `av`.  
> No separate FFmpeg installation required.

---

## Usage

```
ascii-converter [OPTIONS] COMMAND [ARGS]...

Commands:
  image   Image  -> ASCII-art PNG
  video   Video  -> ASCII-art GIF
  pixel   Image or video -> pixel-art PNG / GIF

Options:
  --version   Show the version and exit.
  -h, --help  Show this message and exit.
```

---

### `image` — ASCII art from images

```
ascii-converter image INPUT [OUTPUT] [OPTIONS]

Arguments:
  INPUT   Source image path
  OUTPUT  Output PNG  [default: <input>_ascii.png]

Options:
  -w, --cols INTEGER      ASCII columns  [default: 120]
  -c, --color [original|green|white]
                          Colour mode  [default: original]
  -f, --font-size INTEGER Font size in pt  [default: 12]
  --simple                Use 10-char ramp instead of 70-char ramp
```

**Examples**

```bash
ascii-converter image photo.jpg
ascii-converter image photo.jpg matrix.png --color green --cols 80 --font-size 14
ascii-converter image photo.jpg minimal.png --color white --simple
```

---

### `video` — ASCII art from videos

```
ascii-converter video INPUT [OUTPUT] [OPTIONS]

Arguments:
  INPUT   Source video path
  OUTPUT  Output GIF  [default: <input>_ascii.gif]

Options:
  -w, --cols INTEGER       ASCII columns per frame  [default: 80]
  -c, --color [original|green|white]
                           Colour mode  [default: green]
  -f, --font-size INTEGER  Font size in pt  [default: 10]
  --fps FLOAT              Output GIF fps  [default: 10.0]
  --max-frames INTEGER     Cap on frames processed  [default: 300]
  --simple                 Use 10-char ramp
```

**Examples**

```bash
ascii-converter video clip.mp4 --color green --fps 12
ascii-converter video clip.mp4 out.gif --color original --cols 100 --max-frames 150
```

---

### `pixel` — Pixel art (images and videos)

Scales the input down to `--width` pixels wide, then renders each low-res pixel
as a solid `--pixel-size × --pixel-size` block.  Works for both image and video inputs
(auto-detected from file extension).

```
ascii-converter pixel INPUT [OUTPUT] [OPTIONS]

Arguments:
  INPUT   Source image or video
  OUTPUT  Output PNG (image) or GIF (video)  [default: <input>_pixel.*]

Options:
  -W, --width INTEGER      Downscale to this width in pixels  [default: 64]
  -p, --pixel-size INTEGER Block size in the output image  [default: 8]
  -c, --color [original|green|white|amber|cyan|red|blue|custom]
                           Colour preset  [default: original]
  --fg HEX                 Foreground colour, e.g. FF0000 or #FF0000
  --bg HEX                 Background colour, e.g. 000000
  --fps FLOAT              Output GIF fps (video only)  [default: 10.0]
  --max-frames INTEGER     Cap on frames (video only)  [default: 300]
```

**Examples**

```bash
# Basic pixel art — original colours, 64-wide, 8px blocks
ascii-converter pixel photo.jpg

# Matrix green-on-black
ascii-converter pixel photo.jpg --color green --width 80 --pixel-size 6

# Custom amber-on-dark-blue
ascii-converter pixel photo.jpg out.png --fg FFB000 --bg 00001A

# Full custom hex override on top of a preset (overrides green's fg)
ascii-converter pixel photo.jpg --color green --fg 00FFAA

# Pixel-art GIF from a video, original colours
ascii-converter pixel clip.mp4 --width 96 --pixel-size 5 --color original --fps 12

# Pixel video, custom neon palette
ascii-converter pixel clip.mp4 out.gif --fg FF00FF --bg 0A0A0A --fps 15
```

---

## Colour modes

### Named presets

| `--color` | Foreground | Background | Vibe |
|---|---|---|---|
| `original` | pixel colour | black | photo-realistic |
| `green` | `#00FF00` | `#000000` | Matrix / hacker |
| `white` | `#FFFFFF` | `#000000` | classic terminal |
| `amber` | `#FFB000` | `#000000` | retro amber monitor |
| `cyan` | `#00FFFF` | `#000000` | cold neon |
| `red` | `#FF3232` | `#000000` | alarm / danger |
| `blue` | `#6495ED` | `#000000` | cool cornflower |

### Custom colours (`--fg` / `--bg`)

Any named preset can be partially overridden:

```bash
# Green preset but with a dark green background instead of black
ascii-converter pixel photo.jpg --color green --bg 001A00

# Fully custom (--color custom)
ascii-converter pixel photo.jpg --color custom --fg FF6600 --bg 1A0000
```

Hex values are accepted with or without the `#` prefix, case-insensitive.

---

## Project structure

```
ascii-converter/
├── src/
│   └── ascii_converter/
│       ├── __init__.py       # version
│       ├── colors.py         # presets, hex parsing, fg/bg luminance mapping
│       ├── core.py           # pixel → ASCII char logic
│       ├── renderer.py       # ASCII grid → PIL Image
│       ├── image_proc.py     # ASCII image pipeline
│       ├── video_proc.py     # ASCII video pipeline
│       ├── pixel_proc.py     # pixel-art image & video pipelines
│       └── cli.py            # Click CLI (image / video / pixel commands)
├── tests/
│   ├── test_colors.py
│   ├── test_core.py
│   ├── test_renderer.py
│   ├── test_cli.py
│   └── test_pixel.py
├── examples/
├── pyproject.toml
├── requirements.txt
├── CLAUDE.md
└── .gitignore
```

---

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src/
mypy src/
```

---

## License

MIT — see [LICENSE](LICENSE).
