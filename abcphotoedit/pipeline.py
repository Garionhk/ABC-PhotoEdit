"""Image processing pipeline.

The working master is stored as **linear-light float32 RGB in 0..1**.
Adjustments are applied in this exact, intentional order:

    1. Exposure (linear multiply)
    2. White balance + tint (per-channel RGB gains, still linear)
    3. Encode to sRGB gamma
    4. Tone curve: Black / Shadow / Highlight / White + Contrast
       (all five folded into one LUT, applied in a single pass)

All tonal sliders are baked into a lookup table for speed, so dragging a
slider is a cheap array index, not a per-pixel recompute.
"""

from __future__ import annotations

from typing import Optional

import numpy as np

from .edit_state import EditState, DEFAULT_TEMP_K


# --------------------------------------------------------------------------
# sRGB transfer function
# --------------------------------------------------------------------------
def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * (c ** (1.0 / 2.4)) - 0.055)


# --------------------------------------------------------------------------
# White balance
# --------------------------------------------------------------------------
def kelvin_to_rgb(kelvin: float) -> np.ndarray:
    """Approximate sRGB of a blackbody at ``kelvin`` (Tanner Helland model).

    Returns a normalized float array; low Kelvin is reddish, high is bluish
    (true blackbody physics).
    """
    t = np.clip(kelvin, 1000.0, 40000.0) / 100.0

    # Red
    if t <= 66:
        r = 255.0
    else:
        r = 329.698727446 * ((t - 60.0) ** -0.1332047592)

    # Green
    if t <= 66:
        g = 99.4708025861 * np.log(t) - 161.1195681661
    else:
        g = 288.1221695283 * ((t - 60.0) ** -0.0755148492)

    # Blue
    if t >= 66:
        b = 255.0
    elif t <= 19:
        b = 0.0
    else:
        b = 138.5177312231 * np.log(t - 10.0) - 305.0447927307

    rgb = np.array([r, g, b], dtype=np.float64)
    return np.clip(rgb, 0.0, 255.0) / 255.0


def wb_gains(temp_k: float, tint: float) -> np.ndarray:
    """Per-channel linear gains for the WB controls.

    Convention (clearly labelled in the UI):
      * Temperature: higher Kelvin -> warmer image (more orange), matching
        the Lightroom "correction temperature" mental model. At the default
        of 6500 K the gains are neutral.
      * Tint: positive -> magenta (green channel reduced); negative -> green.
    """
    neutral = kelvin_to_rgb(DEFAULT_TEMP_K)
    target = kelvin_to_rgb(temp_k)
    gains = neutral / np.maximum(target, 1e-6)
    gains = gains / gains[1]  # normalize so green stays put

    # Tint: shift the green channel. +100 magenta removes green, -100 adds it.
    gains[1] *= 1.0 - (tint / 100.0) * 0.5
    return gains.astype(np.float32)


def auto_wb(master_linear: np.ndarray) -> tuple[float, float]:
    """Gray-world auto white balance -> (temp_k, tint).

    Estimates neutral gains from the scene average, then finds the Kelvin
    temperature whose red/blue balance best matches, plus a residual tint.
    """
    means = master_linear.reshape(-1, 3).mean(axis=0)
    means = np.maximum(means, 1e-6)
    gray = means.mean()
    target_gain = gray / means  # gains that would neutralize the cast

    target_rb = target_gain[0] / target_gain[2]
    best_t, best_err = DEFAULT_TEMP_K, float("inf")
    for t in range(2000, 12001, 100):
        g = wb_gains(float(t), 0.0)
        err = abs((g[0] / g[2]) - target_rb)
        if err < best_err:
            best_err, best_t = err, t

    g = wb_gains(float(best_t), 0.0)
    resid_green = float(target_gain[1] / g[1])
    tint = (1.0 - resid_green) / 0.5 * 100.0
    tint = float(np.clip(tint, -100.0, 100.0))
    return float(best_t), tint


# --------------------------------------------------------------------------
# Parametric tone curve -> LUT
# --------------------------------------------------------------------------
def build_tone_lut(state: EditState, size: int = 256) -> np.ndarray:
    """Build a 0..1 lookup table folding the five tonal controls together.

    Operates in the display (gamma) domain, matching the Lightroom model:
      * Black / White move the endpoints (deep shadows / brightest highlights)
      * Shadow / Highlight lift or compress the lower / upper midtones
      * Contrast is a gentle S-curve pivoting around mid-grey
    """
    x = np.linspace(0.0, 1.0, size, dtype=np.float64)
    out = x.copy()
    s = 1.0 / 100.0

    # Zone weights (each peaks in its tonal region, fades to zero elsewhere).
    w_black = np.clip(1.0 - x / 0.25, 0.0, 1.0)
    w_white = np.clip((x - 0.75) / 0.25, 0.0, 1.0)
    w_shadow = np.clip(1.0 - np.abs(x - 0.25) / 0.25, 0.0, 1.0)
    w_high = np.clip(1.0 - np.abs(x - 0.75) / 0.25, 0.0, 1.0)

    out += (state.black * s) * 0.25 * w_black
    out += (state.white * s) * 0.25 * w_white
    out += (state.shadow * s) * 0.25 * w_shadow
    out += (state.highlight * s) * 0.25 * w_high

    # Contrast S-curve: steepens slope at mid, anchored (zero effect) at ends.
    c = state.contrast * s
    out += c * 0.5 * (x - 0.5) * (1.0 - (2.0 * x - 1.0) ** 2)

    return np.clip(out, 0.0, 1.0)


# --------------------------------------------------------------------------
# Full render
# --------------------------------------------------------------------------
def _apply_linear_stage(master_linear: np.ndarray, state: EditState) -> np.ndarray:
    """Exposure + white balance, kept in linear light."""
    img = master_linear * np.float32(2.0 ** state.exposure_ev)
    img = img * wb_gains(state.temp_k, state.tint)
    return np.clip(img, 0.0, 1.0)


def render_display(master_linear: np.ndarray, state: EditState) -> np.ndarray:
    """Render to an 8-bit ``uint8`` RGB array for on-screen preview/histogram."""
    lin = _apply_linear_stage(master_linear, state)
    gamma = linear_to_srgb(lin)
    lut = build_tone_lut(state, 256).astype(np.float32)
    idx = (gamma * 255.0 + 0.5).astype(np.int32)
    np.clip(idx, 0, 255, out=idx)
    out = lut[idx]
    return (out * 255.0 + 0.5).astype(np.uint8)


def render_export(master_linear: np.ndarray, state: EditState,
                  bit_depth: int = 8) -> np.ndarray:
    """Render the full pipeline for export.

    Returns ``uint8`` (bit_depth=8) or ``uint16`` (bit_depth=16) RGB.
    The crop, if any, is applied here.
    """
    lin = _apply_linear_stage(master_linear, state)
    gamma = linear_to_srgb(lin)

    if bit_depth == 16:
        lut = build_tone_lut(state, 65536).astype(np.float32)
        idx = (gamma * 65535.0 + 0.5).astype(np.int32)
        np.clip(idx, 0, 65535, out=idx)
        out = lut[idx]
        out = (out * 65535.0 + 0.5).astype(np.uint16)
    else:
        lut = build_tone_lut(state, 256).astype(np.float32)
        idx = (gamma * 255.0 + 0.5).astype(np.int32)
        np.clip(idx, 0, 255, out=idx)
        out = lut[idx]
        out = (out * 255.0 + 0.5).astype(np.uint8)

    return apply_crop(out, state.crop)


def apply_crop(arr: np.ndarray, crop: Optional[tuple]) -> np.ndarray:
    """Crop an array given a normalized ``(x, y, w, h)`` rect, else passthrough."""
    if not crop:
        return arr
    h, w = arr.shape[:2]
    x, y, cw, ch = crop
    x0 = int(round(x * w))
    y0 = int(round(y * h))
    x1 = int(round((x + cw) * w))
    y1 = int(round((y + ch) * h))
    x0, x1 = max(0, min(x0, w)), max(0, min(x1, w))
    y0, y1 = max(0, min(y0, h)), max(0, min(y1, h))
    if x1 <= x0 or y1 <= y0:
        return arr
    return arr[y0:y1, x0:x1]
