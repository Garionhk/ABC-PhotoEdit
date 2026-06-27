"""EditState — the in-memory parameter store for non-destructive editing.

Every adjustment is a number held here. The render pipeline consumes an
EditState and produces pixels on demand; the original image is never touched.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional, Tuple


# Default / neutral white-balance temperature in Kelvin.
DEFAULT_TEMP_K = 6500.0


@dataclass
class EditState:
    """All edit parameters for a single image.

    Crop is stored as a normalized rectangle ``(x, y, w, h)`` in the
    0..1 coordinate space of the *full-resolution master*, so it is
    independent of proxy/preview scaling. ``None`` means "no crop".
    """

    # --- Tone / exposure ---
    exposure_ev: float = 0.0          # -3.0 .. +3.0 EV (linear multiply)
    contrast: float = 0.0             # -100 .. +100

    # --- Tonal range (parametric tone curve) ---
    black: float = 0.0                # -100 .. +100
    shadow: float = 0.0               # -100 .. +100
    highlight: float = 0.0            # -100 .. +100
    white: float = 0.0                # -100 .. +100

    # --- White balance ---
    temp_k: float = DEFAULT_TEMP_K    # 2000 .. 12000 Kelvin
    tint: float = 0.0                 # -100 (green) .. +100 (magenta)

    # --- Crop ---
    crop: Optional[Tuple[float, float, float, float]] = None

    def reset(self) -> None:
        """Zero every adjustment back to neutral (keeps no crop)."""
        self.exposure_ev = 0.0
        self.contrast = 0.0
        self.black = 0.0
        self.shadow = 0.0
        self.highlight = 0.0
        self.white = 0.0
        self.temp_k = DEFAULT_TEMP_K
        self.tint = 0.0
        self.crop = None

    def copy(self) -> "EditState":
        return replace(self)

    def neutral_copy(self) -> "EditState":
        """A copy with all adjustments zeroed but crop preserved.

        Used by the Before/After toggle so the comparison keeps framing.
        """
        n = EditState()
        n.crop = self.crop
        return n

    def is_neutral(self) -> bool:
        return (
            self.exposure_ev == 0.0
            and self.contrast == 0.0
            and self.black == 0.0
            and self.shadow == 0.0
            and self.highlight == 0.0
            and self.white == 0.0
            and self.temp_k == DEFAULT_TEMP_K
            and self.tint == 0.0
        )

    def to_dict(self) -> dict:
        return {
            "exposure_ev": self.exposure_ev,
            "contrast": self.contrast,
            "black": self.black,
            "shadow": self.shadow,
            "highlight": self.highlight,
            "white": self.white,
            "temp_k": self.temp_k,
            "tint": self.tint,
            "crop": list(self.crop) if self.crop else None,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "EditState":
        s = cls()
        for k in ("exposure_ev", "contrast", "black", "shadow",
                  "highlight", "white", "temp_k", "tint"):
            if k in d and d[k] is not None:
                setattr(s, k, float(d[k]))
        crop = d.get("crop")
        s.crop = tuple(crop) if crop else None
        return s
