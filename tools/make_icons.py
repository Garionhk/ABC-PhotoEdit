"""Generate the ABC-PhotoEdit icon pack from a single source PNG.

Outputs into ``abcphotoedit/assets/``:
  * icon.png   — 512px master used for the in-app window icon
  * icon.ico   — multi-resolution Windows icon (for the .exe + window)
  * icon.icns  — macOS icon (best-effort; Pillow >= 8.3)

Usage:  python tools/make_icons.py [SOURCE.png]
Defaults to the 1024px source bundled in this repo if no path is given.
"""

from __future__ import annotations

import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "abcphotoedit", "assets")
DEFAULT_SOURCE = os.path.join(ASSETS, "icon_source.png")

ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]


def main(source: str) -> int:
    if not os.path.isfile(source):
        print(f"Source image not found: {source}")
        return 1

    os.makedirs(ASSETS, exist_ok=True)
    img = Image.open(source).convert("RGBA")
    print(f"Source: {source}  {img.size}")

    # Keep a copy of the source in the repo for reproducibility.
    src_copy = os.path.join(ASSETS, "icon_source.png")
    if os.path.abspath(source) != os.path.abspath(src_copy):
        img.save(src_copy)

    # 512px PNG master for the runtime window icon.
    png_path = os.path.join(ASSETS, "icon.png")
    img.resize((512, 512), Image.LANCZOS).save(png_path)
    print(f"  wrote {png_path}")

    # Multi-resolution Windows .ico.
    ico_path = os.path.join(ASSETS, "icon.ico")
    img.save(ico_path, format="ICO",
             sizes=[(s, s) for s in ICO_SIZES])
    print(f"  wrote {ico_path}  sizes={ICO_SIZES}")

    # macOS .icns (best effort — not all Pillow builds support ICNS write).
    icns_path = os.path.join(ASSETS, "icon.icns")
    try:
        icns_src = img.resize((1024, 1024), Image.LANCZOS)
        icns_src.save(icns_path, format="ICNS")
        print(f"  wrote {icns_path}")
    except Exception as exc:  # noqa: BLE001
        print(f"  (skipped icon.icns — {exc};\n"
              f"   on macOS build it with: iconutil -c icns icon.iconset)")

    print("Done.")
    return 0


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SOURCE
    raise SystemExit(main(src))
