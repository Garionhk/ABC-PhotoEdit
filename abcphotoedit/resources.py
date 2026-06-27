"""Locate bundled resource files in both development and frozen (PyInstaller).

PyInstaller unpacks bundled data to a temp dir exposed as ``sys._MEIPASS``;
in development the files sit next to the package. ``resource_path`` resolves
either case.
"""

from __future__ import annotations

import os
import sys

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))


def resource_path(*parts: str) -> str:
    """Absolute path to a bundled resource (e.g. ``resource_path('assets', 'icon.png')``)."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        # Bundled as: <_MEIPASS>/abcphotoedit/<parts...>
        candidate = os.path.join(base, "abcphotoedit", *parts)
        if os.path.exists(candidate):
            return candidate
        return os.path.join(base, *parts)
    return os.path.join(_PKG_DIR, *parts)


def icon_path() -> str:
    """Path to the application icon (.ico on Windows, .png elsewhere)."""
    ico = resource_path("assets", "icon.ico")
    if sys.platform.startswith("win") and os.path.exists(ico):
        return ico
    return resource_path("assets", "icon.png")
