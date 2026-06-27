"""Minimal 16-bit RGB PNG / TIFF encoders (stdlib + numpy only).

Pillow has no true 16-bit-per-channel RGB mode — it silently downconverts to
8-bit. To honour the spec's 16-bit PNG/TIFF requirement without pulling in
extra dependencies, these encoders write the files directly. They embed the
sRGB ICC profile and DPI metadata, matching the 8-bit path.

8-bit output still goes through Pillow (which handles it well, including TIFF
LZW); these are used only for the 16-bit case.
"""

from __future__ import annotations

import struct
import zlib
from typing import Optional

import numpy as np


# --------------------------------------------------------------------------
# PNG (16-bit, color type 2 = truecolor RGB)
# --------------------------------------------------------------------------
def write_png16(path: str, rgb16: np.ndarray, dpi: int = 300,
                icc: Optional[bytes] = None) -> None:
    h, w = rgb16.shape[:2]
    be = np.ascontiguousarray(rgb16.astype(">u2"))  # PNG samples are big-endian
    row_bytes = w * 3 * 2
    flat = be.tobytes()

    # Filter type 0 (None) prepended to each scanline.
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += flat[y * row_bytes:(y + 1) * row_bytes]
    idat = zlib.compress(bytes(raw), 9)

    def chunk(typ: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(typ + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + typ + payload + struct.pack(">I", crc)

    out = bytearray(b"\x89PNG\r\n\x1a\n")
    # IHDR: width, height, bit depth 16, color type 2, compression 0, filter 0, interlace 0
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0))
    if icc:
        comp = zlib.compress(icc, 9)
        out += chunk(b"iCCP", b"sRGB\x00\x00" + comp)  # name, null, method 0, data
    ppm = int(round(dpi / 0.0254))                     # pixels per metre
    out += chunk(b"pHYs", struct.pack(">IIB", ppm, ppm, 1))
    out += chunk(b"IDAT", idat)
    out += chunk(b"IEND", b"")

    with open(path, "wb") as f:
        f.write(out)


# --------------------------------------------------------------------------
# TIFF (16-bit RGB, little-endian; uncompressed or Deflate)
# --------------------------------------------------------------------------
_SHORT, _LONG, _RATIONAL, _UNDEFINED = 3, 4, 5, 7
_TYPE_SIZE = {_SHORT: 2, _LONG: 4, _RATIONAL: 8, _UNDEFINED: 1}


def write_tiff16(path: str, rgb16: np.ndarray, dpi: int = 300,
                 icc: Optional[bytes] = None, compression: str = "none") -> None:
    h, w = rgb16.shape[:2]
    pixels = np.ascontiguousarray(rgb16.astype("<u2")).tobytes()

    if compression and compression.lower() in ("deflate", "tiff_deflate"):
        strip = zlib.compress(pixels, 9)
        comp_tag = 8  # Adobe Deflate
    else:
        strip = pixels
        comp_tag = 1  # none

    # External blobs (values that don't fit in a 4-byte IFD value field).
    bits_per_sample = struct.pack("<3H", 16, 16, 16)
    sample_format = struct.pack("<3H", 1, 1, 1)         # unsigned integer
    x_res = struct.pack("<II", dpi, 1)
    y_res = struct.pack("<II", dpi, 1)
    icc_blob = icc if icc else b""

    # Build the tag list. Each: (tag, type, count, inline_value or None, external or None)
    tags = [
        (256, _LONG, 1, w, None),                       # ImageWidth
        (257, _LONG, 1, h, None),                       # ImageLength
        (258, _SHORT, 3, None, bits_per_sample),        # BitsPerSample
        (259, _SHORT, 1, comp_tag, None),               # Compression
        (262, _SHORT, 1, 2, None),                      # Photometric = RGB
        (273, _LONG, 1, 0, None),                       # StripOffsets (patched)
        (277, _SHORT, 1, 3, None),                      # SamplesPerPixel
        (278, _LONG, 1, h, None),                       # RowsPerStrip
        (279, _LONG, 1, len(strip), None),              # StripByteCounts
        (282, _RATIONAL, 1, None, x_res),               # XResolution
        (283, _RATIONAL, 1, None, y_res),               # YResolution
        (296, _SHORT, 1, 2, None),                      # ResolutionUnit = inch
        (339, _SHORT, 3, None, sample_format),          # SampleFormat
    ]
    if icc_blob:
        tags.append((34675, _UNDEFINED, len(icc_blob), None, icc_blob))

    tags.sort(key=lambda t: t[0])
    n = len(tags)

    ifd_offset = 8
    ifd_size = 2 + 12 * n + 4
    ext_offset = ifd_offset + ifd_size

    # Place externals, recording their offsets.
    ext_data = bytearray()
    ext_positions = {}
    for tag, typ, count, inline, ext in tags:
        if ext is not None:
            ext_positions[tag] = ext_offset + len(ext_data)
            ext_data += ext
            if len(ext_data) % 2:               # keep word alignment
                ext_data += b"\x00"

    strip_offset = ext_offset + len(ext_data)

    # Assemble the IFD.
    ifd = bytearray()
    ifd += struct.pack("<H", n)
    for tag, typ, count, inline, ext in tags:
        if tag == 273:                          # StripOffsets -> where pixels land
            value_bytes = struct.pack("<I", strip_offset)
        elif ext is not None:
            value_bytes = struct.pack("<I", ext_positions[tag])
        else:
            size = _TYPE_SIZE[typ] * count
            if typ == _SHORT:
                value_bytes = struct.pack("<H", inline) + b"\x00\x00"
            else:  # LONG
                value_bytes = struct.pack("<I", inline)
            value_bytes = value_bytes[:4].ljust(4, b"\x00")
        ifd += struct.pack("<HHI", tag, typ, count) + value_bytes
    ifd += struct.pack("<I", 0)                 # no next IFD

    header = b"II" + struct.pack("<HI", 42, ifd_offset)

    with open(path, "wb") as f:
        f.write(header)
        f.write(ifd)
        f.write(ext_data)
        f.write(strip)
