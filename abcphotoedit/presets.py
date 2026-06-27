"""Crop presets — print sizes with aspect ratio and physical dimensions.

Each preset knows both its aspect *ratio* and a *target print size in inches*
so the app can compute effective PPI and warn when a crop is too small to
print sharply (< 300 PPI).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


TARGET_PPI = 300  # threshold below which a print is flagged as "soft"


@dataclass(frozen=True)
class CropPreset:
    name: str
    long_in: float          # long edge in inches
    short_in: float         # short edge in inches

    @property
    def ratio(self) -> float:
        """Aspect ratio expressed as long / short (>= 1.0)."""
        return self.long_in / self.short_in

    @property
    def min_long_px(self) -> int:
        return round(self.long_in * TARGET_PPI)

    @property
    def min_short_px(self) -> int:
        return round(self.short_in * TARGET_PPI)


# Ordered for the dropdown. None entries are handled separately in the UI.
PRINT_PRESETS: List[CropPreset] = [
    CropPreset("4 × 6 in", 6, 4),
    CropPreset("5 × 7 in", 7, 5),
    CropPreset("6 × 8 in", 8, 6),
    CropPreset("8 × 10 in", 10, 8),
    CropPreset("8 × 12 in", 12, 8),
    CropPreset("11 × 14 in", 14, 11),
    CropPreset("12 × 18 in", 18, 12),
    CropPreset("16 × 20 in", 20, 16),
    CropPreset("A4 (210 × 297 mm)", 297 / 25.4, 210 / 25.4),
    CropPreset("Letter (8.5 × 11 in)", 11, 8.5),
    CropPreset("Square 8 × 8 in", 8, 8),
]


def preset_by_name(name: str) -> Optional[CropPreset]:
    for p in PRINT_PRESETS:
        if p.name == name:
            return p
    return None


def effective_ppi(crop_long_px: float, preset: CropPreset) -> float:
    """Effective PPI along the long edge for the given crop."""
    if preset.long_in <= 0:
        return 0.0
    return crop_long_px / preset.long_in
