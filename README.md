# ABC-PhotoEdit

**English** · [繁體中文](README.zh-Hant.md)

A lightweight, beginner-friendly desktop photo editor. It deliberately exposes
only a small, well-chosen set of controls so a newcomer can correct exposure,
set white balance, crop to a print size, and export — without the complexity of
Lightroom / Capture One.

**Guiding principle: fewer controls, clear feedback, honest warnings.**

Built to [`photo_editor_spec.md`](photo_editor_spec.md).

## Features

### Editing
- **Non-destructive editing** — the original file is never modified. Every
  adjustment is just a number in an `EditState`; the pipeline renders pixels on
  demand, and *Reset* simply zeroes the numbers.
- **Proxy preview, full-res export** — the image is decoded once into a
  full-resolution linear-light working master; a downscaled proxy (~2000 px long
  edge) drives all live interaction, and the full pipeline runs on the master
  only at export. Decode and export run on worker threads so the UI stays
  responsive.
- **Adjust** — Exposure (±3 EV), Contrast, tonal range (Black / Shadow /
  Highlight / White folded into a single parametric tone-curve LUT), and white
  balance (Kelvin temperature + green↔magenta tint + **Auto WB** gray-world
  estimate). Every slider has a live numeric readout, and **double-clicking the
  slider _or_ its label resets it**.
- **Live RGB histogram** with highlight/shadow **clipping triangles** — the key
  teaching tool, updating as you drag.
- **Crop** — two modes:
  - **Preset (print-aware):** locks to a print aspect ratio with draggable
    handles and a live readout of aspect, pixel size, and **effective PPI**,
    colour-coded green at ≥ 300 PPI and amber below (with a plain-language "may
    look soft in print" note). Presets include 4×6, 5×7, 6×8, 8×10, 8×12, 11×14,
    12×18, 16×20, A4, **US Letter**, Square, and a **Custom** size you type in
    (inches / cm / mm). A **Landscape / Portrait** switch flips the ratio to
    either orientation (defaults to the photo's own).
  - **Pixel (free):** free-draw box, no ratio lock, reports raw pixel size.

  The crop is shown applied in the preview whenever you leave the Crop tab, so
  what you see is what you export.
- **Before/After** (hold the toolbar button) and **Reset all**.

### Input / output
- **RAW + bitmap input:** CR2/CR3, NEF, ARW, RAF, DNG, ORF, RW2 (plus PEF, SRW,
  NRW, RWL) via `rawpy`, and JPG / PNG / TIFF / BMP / WebP via Pillow. RAW gets
  full Kelvin white balance decoded with neutral settings; JPG/PNG shows an
  honest "Limited on JPG/PNG" hint because WB is approximated on already-developed
  pixels.
- **Export / Convert** — output to **JPG / PNG / TIFF**, each with a one-line
  purpose hint:
  - **JPG** — 8-bit, sRGB profile embedded, DPI metadata written, quality slider
    (suggests 90).
  - **PNG** — lossless, **8-bit or true 16-bit**.
  - **TIFF** — **8-bit or true 16-bit**, optional LZW / Deflate compression.

  Pillow has no real 16-bit-per-channel RGB mode, so genuine 16-bit PNG/TIFF are
  written by a small dependency-free encoder (`raw_encoders.py`) that still
  embeds the sRGB profile and DPI.
- **Two ways to save**, both running the full pipeline on the full-resolution
  master:
  - The toolbar **Export current view…** (Ctrl+E) — one click; a small dialog
    lets you pick the format (and JPG quality / bit depth) on the spot, then
    saves the current adjustments **and** crop.
  - The **Convert** tab — full format controls (bit depth, quality, TIFF
    compression, DPI) with a **Convert image…** button. Ideal for converting a
    photo to another format.

### Accessibility & localization (built for seniors)
- **Font size** — choose **Small** or **Medium** from the toolbar; the whole UI
  scales live (fonts, sliders, handles, controls, and the side-panel width).
- **Languages** — **English** and **Traditional Chinese (繁體中文)**, switchable
  live from the toolbar with no restart.

## Install & run

```bash
pip install -r requirements.txt
python main.py
```

Requires Python 3.9+ (developed on 3.12). Dependencies: **PySide6, rawpy,
Pillow, NumPy**. `rawpy` ships libraw wheels for Windows and macOS; if you only
edit JPG/PNG/TIFF, the RAW decoder is imported lazily and isn't needed until you
open a RAW file.

## Package as a standalone app

PyInstaller does **not** cross-compile — build on each OS natively.

**Windows (single .exe):** just run **`build.bat`** (double-click it). It
installs the dependencies + PyInstaller, regenerates the icon pack if needed,
and produces a single self-contained executable with the app icon:

```
dist\ABC-PhotoEdit.exe
```

**macOS (.app):** run **`build.sh`** *on a Mac* (PyInstaller cannot
cross-compile from Windows). It mirrors `build.bat`, builds a crisp `.icns` via
`iconutil`, and produces the app bundle:

```bash
chmod +x build.sh
./build.sh                # → dist/ABC-PhotoEdit.app
```

**Any OS (via the spec directly):**

```bash
pip install pyinstaller
pyinstaller --noconfirm ABC-PhotoEdit.spec
```

- Windows → `dist\ABC-PhotoEdit.exe` (one-file, icon embedded)
- macOS → `dist/ABC-PhotoEdit.app` (sign + notarize for distribution outside the
  App Store to avoid Gatekeeper warnings; on an unsigned build, first launch via
  right-click → Open)

### App icon

The icon lives in `abcphotoedit/assets/` (`icon.ico` for Windows, `icon.icns`
for macOS, `icon.png` for the in-app window icon). To regenerate the whole pack
from the source art:

```bash
python tools/make_icons.py            # uses abcphotoedit/assets/icon_source.png
```

## Architecture

| File | Responsibility |
|---|---|
| `abcphotoedit/edit_state.py` | Non-destructive parameter store + JSON (de)serialize |
| `abcphotoedit/pipeline.py` | Exposure / WB / tone-curve LUT, render, crop, Auto WB |
| `abcphotoedit/image_io.py` | RAW + bitmap decode, proxy build, export encode |
| `abcphotoedit/raw_encoders.py` | Dependency-free true-16-bit PNG / TIFF writers |
| `abcphotoedit/presets.py` | Print-size crop presets + effective-PPI math |
| `abcphotoedit/workers.py` | Decode / export `QThread`s |
| `abcphotoedit/histogram.py` | Live RGB histogram + clipping indicators |
| `abcphotoedit/canvas.py` | `QGraphicsView` canvas, pan/zoom, crop overlay |
| `abcphotoedit/widgets.py` | Labeled slider (readout + double-click reset), headers |
| `abcphotoedit/panels.py` | Adjust / Crop / Export panels (+ `retranslate()`) |
| `abcphotoedit/main_window.py` | Orchestration, toolbar, Before/After, settings |
| `abcphotoedit/theme.py` | Amber "glass" dark theme + scalable-font stylesheet |
| `abcphotoedit/i18n.py` | English / Traditional Chinese translations (`tr()`) |
| `abcphotoedit/app.py` | Entry point, theme + font setup |
| `main.py` | Launcher (`python main.py`) |

### Processing order (intentional)

```
Decode → 16-bit linear-light working master
  1. Exposure        (linear multiply, 2 ** EV)
  2. White balance   (per-channel RGB gains) + tint
  3. sRGB gamma encode
  4. Tone curve      (Black / Shadow / Highlight / White + Contrast, one LUT)
  → Crop → Encode (JPG / PNG / TIFF, sRGB profile + DPI)
```

The proxy runs this pipeline for live preview; export runs the identical
pipeline on the full-resolution master.

## Design

The interface uses a dark "glass" theme with an amber accent
(`#FF8A1E → #FFB445`): rounded card panels, pill-style Adjust/Crop/Export tabs,
gradient-fill sliders, and monospace numeric readouts. Colours and sizes are
centralized in `theme.py`; sizes scale with the chosen font size.

## Known limitations (v1)

- Works internally in **sRGB**; full ICC / wide-gamut colour management is out of
  scope.
- **Single-image** workflow — no batch, catalog, or library.
- No straighten/rotate, spot removal, masking, or local adjustments (likely v1.5).
- White balance on JPG/PNG is an approximation applied to already-developed pixels.
- Font-size and language choices are not persisted between launches (the app
  starts at Small / English).
