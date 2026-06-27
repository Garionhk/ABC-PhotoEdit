"""Image decode, proxy generation, and export encoding.

Decode produces a single full-resolution, 16-bit-derived, **linear-light
float32** working master. The original file is only ever read.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

import numpy as np
from PIL import Image, ImageCms

from . import pipeline, raw_encoders

# Pillow safety: allow large photos.
Image.MAX_IMAGE_PIXELS = None

RAW_EXTENSIONS = {
    ".cr2", ".cr3", ".nef", ".arw", ".raf", ".dng", ".orf", ".rw2",
    ".pef", ".srw", ".raw", ".rwl", ".nrw",
}
BITMAP_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp"}

PROXY_LONG_EDGE = 2000


@dataclass
class LoadedImage:
    """A decoded image plus everything the UI needs to reason about it."""

    master_linear: np.ndarray          # (H, W, 3) float32, linear 0..1
    proxy_linear: np.ndarray           # downscaled copy for live preview
    is_raw: bool
    path: str
    width: int
    height: int
    camera_wb: Optional[np.ndarray] = None  # as-shot multipliers (RAW only)


def is_supported(path: str) -> bool:
    ext = os.path.splitext(path)[1].lower()
    return ext in RAW_EXTENSIONS or ext in BITMAP_EXTENSIONS


def supported_filter() -> str:
    raws = " ".join("*" + e for e in sorted(RAW_EXTENSIONS))
    bmps = " ".join("*" + e for e in sorted(BITMAP_EXTENSIONS))
    return (
        f"All images ({raws} {bmps});;"
        f"RAW ({raws});;"
        f"JPEG / PNG / TIFF ({bmps});;"
        f"All files (*)"
    )


# --------------------------------------------------------------------------
# Decode
# --------------------------------------------------------------------------
def _decode_raw(path: str) -> tuple[np.ndarray, Optional[np.ndarray]]:
    import rawpy  # imported lazily so bitmap-only use doesn't require libraw

    with rawpy.imread(path) as raw:
        try:
            cam_wb = np.asarray(raw.camera_whitebalance, dtype=np.float64)
        except Exception:
            cam_wb = None

        rgb16 = raw.postprocess(
            use_camera_wb=False,
            use_auto_wb=False,
            no_auto_bright=True,
            output_bps=16,
            gamma=(1, 1),               # linear working buffer
            output_color=rawpy.ColorSpace.sRGB,
            user_flip=0,
        )

    master = rgb16.astype(np.float32) / 65535.0

    # Seed the look with the camera's as-shot WB so the master is sensible;
    # the user's temp/tint then act relative to that neutral.
    if cam_wb is not None and cam_wb[:3].max() > 0:
        g = cam_wb[:3].astype(np.float32)
        g = g / g[1]                    # normalize to green
        master = np.clip(master * g, 0.0, 1.0)

    return master, cam_wb


def _decode_bitmap(path: str) -> np.ndarray:
    with Image.open(path) as im:
        im = im.convert("RGB")
        arr = np.asarray(im)

    if arr.dtype == np.uint16:
        srgb = arr.astype(np.float32) / 65535.0
    else:
        srgb = arr.astype(np.float32) / 255.0

    # JPG/PNG are gamma-encoded sRGB; linearize so exposure/WB math is correct.
    return pipeline.srgb_to_linear(srgb).astype(np.float32)


def _make_proxy(master: np.ndarray, long_edge: int = PROXY_LONG_EDGE) -> np.ndarray:
    h, w = master.shape[:2]
    longest = max(h, w)
    if longest <= long_edge:
        return master.copy()

    scale = long_edge / longest
    new_w = max(1, round(w * scale))
    new_h = max(1, round(h * scale))

    # Resize per channel in float ("F") mode — fast and precision-preserving.
    chans = []
    for i in range(3):
        ch = Image.fromarray(master[:, :, i], mode="F")
        ch = ch.resize((new_w, new_h), Image.BILINEAR)
        chans.append(np.asarray(ch, dtype=np.float32))
    return np.clip(np.stack(chans, axis=-1), 0.0, 1.0)


def load_image(path: str) -> LoadedImage:
    """Decode ``path`` once into a master + proxy. Raises on failure."""
    ext = os.path.splitext(path)[1].lower()
    is_raw = ext in RAW_EXTENSIONS

    if is_raw:
        master, cam_wb = _decode_raw(path)
    else:
        master, cam_wb = _decode_bitmap(path), None

    h, w = master.shape[:2]
    proxy = _make_proxy(master)
    return LoadedImage(
        master_linear=master,
        proxy_linear=proxy,
        is_raw=is_raw,
        path=path,
        width=w,
        height=h,
        camera_wb=cam_wb,
    )


# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------
def _srgb_profile_bytes() -> bytes:
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def export_image(rgb: np.ndarray, out_path: str, fmt: str, *,
                 quality: int = 90, dpi: int = 300,
                 tiff_compression: Optional[str] = None) -> None:
    """Encode a rendered RGB array to disk with sRGB profile + DPI metadata.

    ``fmt`` is one of ``"JPEG"``, ``"PNG"``, ``"TIFF"``.
    ``rgb`` is uint8 or uint16 (uint16 only valid for PNG / TIFF).
    """
    fmt = fmt.upper()
    icc = _srgb_profile_bytes()

    if fmt == "JPEG":
        if rgb.dtype != np.uint8:
            rgb = (rgb.astype(np.float32) / 257.0 + 0.5).astype(np.uint8)
        im = Image.fromarray(rgb, mode="RGB")
        im.save(out_path, format="JPEG", quality=int(quality),
                subsampling=0, icc_profile=icc, dpi=(dpi, dpi))

    elif fmt == "PNG":
        if rgb.dtype == np.uint16:
            # Pillow has no true 16-bit RGB mode; use the direct encoder.
            raw_encoders.write_png16(out_path, rgb, dpi=dpi, icc=icc)
        else:
            im = Image.fromarray(rgb, mode="RGB")
            im.save(out_path, format="PNG", icc_profile=icc, dpi=(dpi, dpi))

    elif fmt == "TIFF":
        if rgb.dtype == np.uint16:
            raw_encoders.write_tiff16(
                out_path, rgb, dpi=dpi, icc=icc,
                compression=tiff_compression or "none")
        else:
            im = Image.fromarray(rgb, mode="RGB")
            save_kwargs = dict(format="TIFF", icc_profile=icc, dpi=(dpi, dpi))
            if tiff_compression and tiff_compression.lower() != "none":
                save_kwargs["compression"] = tiff_compression
            im.save(out_path, **save_kwargs)

    else:
        raise ValueError(f"Unsupported export format: {fmt}")
