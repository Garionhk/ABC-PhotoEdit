# Simple Photo Editor — Build Specification

## 1. Purpose

A lightweight desktop photo editor aimed at **beginner photographers**. It deliberately exposes only a small, well-chosen set of controls so a newcomer can correct exposure, set white balance, crop to a print size, and export — without facing the complexity of Lightroom/Capture One.

The guiding principle for every UX decision: **fewer controls, clear feedback, honest warnings.**

## 2. Platforms & distribution

- Must run on **macOS** and **Windows** from a single codebase.
- Packaged as a standalone app per OS with **PyInstaller** (`--onefile` or onedir):
  - Windows: `.exe`
  - macOS: `.app` (note: PyInstaller builds are not cross-compiled — build on each OS natively; macOS distribution outside the App Store will need code signing + notarization to avoid Gatekeeper warnings).
- **Single-image workflow only.** No batch mode, no folder/catalog browsing in v1.

## 3. Tech stack

| Concern | Choice |
|---|---|
| UI framework | PySide6 |
| Canvas | `QGraphicsView` (pan/zoom + crop overlay layer) |
| RAW decode | `rawpy` (libraw) |
| JPG/PNG/TIFF I/O | `Pillow` |
| Image math | `NumPy` |
| Packaging | `PyInstaller` |

Dependencies: `PySide6`, `rawpy`, `Pillow`, `numpy`.

## 4. Core architecture principles

These two principles are non-negotiable and shape the whole design.

### 4.1 Non-destructive editing
- The original file is **never modified**.
- Every adjustment is stored as a parameter value in memory (e.g. `exposure_ev = +0.4`, `temp_k = 5200`, `tint = -8`, `black = -20`, …), held in an `EditState` object.
- The render pipeline applies these parameters to pixel data on demand. "Reset" simply zeroes the parameters.
- This makes undo/redo and saved presets cheap to add later.

### 4.2 Proxy preview, full-res export
- On open, decode the image **once** into a full-resolution 16-bit working master.
- Also generate a **downscaled proxy** (fit long edge to ~2000 px, or the viewport size).
- All live slider/crop interaction renders the **proxy** in real time.
- The **full adjustment pipeline runs on the full-res master only at export time.**
- Cache the decoded master so changing a slider never re-decodes the RAW.
- Heavy work (decode, full-res export render) should run on a worker `QThread` to keep the UI responsive.

## 5. Processing pipeline (order is intentional)

```
Input (RAW / JPG / PNG)
   → Decode to 16-bit working image
   → [Adjustment stack, applied in this exact order:]
        1. Exposure (±3 EV)          — linear multiply
        2. White balance + tint      — RGB channel gains
        3. Black / Shadow / Highlight / White — tone curve
        4. Contrast                  — S-curve folded into same curve
   → Crop
   → Export encode (JPG / PNG / TIFF)
```

### 5.1 Decode
- **RAW (rawpy):** decode with neutral settings so the app — not the camera — controls the look:
  - `use_camera_wb=False`, `no_auto_bright=True`, `output_bps=16`, sRGB output, `gamma=(1,1)` to keep a linear working buffer where exposure/WB math is correct.
  - Keep the camera's "as-shot" WB multipliers available so they can seed the WB controls and the auto-WB baseline.
- **JPG/PNG/TIFF (Pillow):** load as-is (typically 8-bit, gamma-encoded, WB already baked). Promote to a float working buffer.

### 5.2 RAW vs JPG/PNG — be honest in the UI
RAW carries true sensor data; JPG/PNG are already developed. The same sliders are offered for both, but on JPG/PNG, exposure and especially white balance are **approximations** applied to baked pixels.
- On RAW: full Kelvin white-balance control.
- On JPG/PNG: still offer warm/cool + tint, but show a small, non-nagging hint like "Limited on JPG/PNG" near the WB control so beginners aren't misled about recovery ability.

### 5.3 Adjustment math
- **Exposure (±3 EV):** in linear light, multiply by `2 ** exposure_ev`. Clamp control range to −3…+3.
- **White balance:**
  - Temperature in **Kelvin** → convert to a target white point (Planckian/blackbody approximation) → compute per-channel RGB gains to move the current neutral to that target.
  - **Tint** = green ↔ magenta. Positive = more magenta (reduce green channel), negative = more green (raise green channel), or vice versa — pick one convention and label clearly.
  - **Auto WB:** gray-world estimate (or use the camera as-shot neutral for RAW) to set temp + tint automatically; user can then fine-tune.
- **Tonal sliders — Black / Shadow / Highlight / White + Contrast:**
  - Implement as a **single parametric tone curve** combining all five, baked into a **16-bit lookup table (LUT)** and applied in one pass for speed.
  - Whites/Blacks move the endpoints; Highlights/Shadows compress or lift the upper/lower midtones; Contrast is an S-curve. This matches the Lightroom mental model beginners may already know.

### 5.4 Color management (v1 scope)
- Work internally in **sRGB**; embed an sRGB profile on export. Full ICC/wide-gamut management is **out of scope for v1** (note as a known limitation).

## 6. Session 1 — Basic image adjustment (UI panel)

Controls, each a slider with a numeric readout and double-click-to-reset:

- **Exposure:** −3.0 … +3.0 EV.
- **Contrast.**
- **Tonal range:** Black, Shadow, Highlight, White (four sliders).
- **White balance:** Temperature (Kelvin) + **Tint (green/magenta)** + an **Auto WB** button.

### 6.1 Histogram (required)
- Live RGB histogram above or beside the adjustment panel, updating as sliders move.
- Show **clipping indicators** — flag blown highlights (pure white) and crushed blacks (pure black), e.g. small triangles at the histogram ends that light up. This is the key teaching tool: it shows beginners *why* a slider matters.

## 7. Session 2 — Crop

Two modes, toggled:

### 7.1 Preset (print-aware) mode
- User picks a print size; the crop overlay locks to that **aspect ratio** with draggable handles.
- A preset carries both a **ratio** and a **target print size in inches**, so the app can check print sharpness:

  > effective PPI = (crop width in pixels) ÷ (print width in inches)

  If effective PPI < **300**, show an **amber warning** explaining the print may look soft (still fine on screen). At ≥300, show green.

- Live readout during drag: **aspect ratio**, **pixel dimensions**, and **effective PPI** (color-coded).

**Preset table (min pixels at 300 PPI):**

| Print size | Ratio | Min pixels @ 300 PPI |
|---|---|---|
| 4 × 6 in | 2:3 | 1200 × 1800 |
| 5 × 7 in | 5:7 | 1500 × 2100 |
| 6 × 8 in | 3:4 | 1800 × 2400 |
| 8 × 10 in | 4:5 | 2400 × 3000 |
| 8 × 12 in | 2:3 | 2400 × 3600 |
| 11 × 14 in | 11:14 | 3300 × 4200 |
| 12 × 18 in | 2:3 | 3600 × 5400 |
| 16 × 20 in | 4:5 | 4800 × 6000 |
| A4 | ~1:1.414 | 2480 × 3508 |
| Square 8 × 8 in | 1:1 | 2400 × 2400 |

### 7.2 Pixel mode
- Free-draw crop box; no ratio lock, no PPI check.
- Readout shows raw pixel width × height only.

### 7.3 Out of scope (note for future)
- Straighten / rotate is **not** in v1 but is a likely v1.5 addition (beginners frequently want to fix crooked horizons).

## 8. Session 3 — Export

Run the full adjustment pipeline on the full-res master, then encode. Each format shows a one-line purpose hint in the UI at point of choice:

- **JPG** — "Best for photo prints and sharing." 8-bit, **sRGB profile embedded**, quality slider (default ~90), **DPI metadata written** so print size is honored.
- **PNG** — "Lossless. For graphics, screenshots, transparency." Offer 8-bit and 16-bit.
- **TIFF** — "For further editing in Photoshop / design work." Offer 8-bit and 16-bit, optional compression.

## 9. UI layout

- **Left or right panel:** the three sessions as tabs or an accordion — Adjust / Crop / Export.
- **Center:** image canvas (`QGraphicsView`) with pan + zoom; crop overlay lives on its own layer.
- **Top of adjust panel:** live histogram with clipping indicators.
- **Global controls:** Open, Reset all, Before/After toggle, Export.

## 10. Build order (de-risk the hard parts first)

1. **Decode + display spike** — open RAW and JPG, show in canvas with pan/zoom, build the proxy, draw the live histogram. Validates `rawpy` + PyInstaller bundling on **both** macOS and Windows early.
2. **Adjustment session** — exposure, WB (Kelvin + tint + auto), tonal curve via LUT, contrast — all live on the proxy with histogram updating.
3. **Crop session** — overlay + handles, preset ratios, PPI warning logic, pixel mode.
4. **Export session** — full-res pipeline render, JPG/PNG/TIFF encoding with sRGB profile + DPI metadata.
5. **Polish** — Before/After toggle, Reset, undo/redo, optional JSON sidecar to reopen edits, cross-platform packaging + (macOS) signing/notarization.

## 11. Acceptance criteria (v1)

- Opens common RAW formats (CR2/CR3, NEF, ARW, RAF, DNG, ORF, RW2) plus JPG and PNG.
- Sliders update the preview in real time without re-decoding the RAW.
- Histogram reflects edits live and flags highlight/shadow clipping.
- Crop preset mode warns when effective PPI < 300; pixel mode reports pixel dimensions.
- Export produces correct JPG (sRGB + DPI), PNG, and TIFF at full resolution.
- Original files are never altered.
- Runs as a packaged app on both macOS and Windows.

## 12. Explicitly out of scope (v1)

- Batch processing / multiple images.
- Straighten/rotate, spot removal, masking, local adjustments.
- Wide-gamut / full ICC color management.
- Catalog / library management.
