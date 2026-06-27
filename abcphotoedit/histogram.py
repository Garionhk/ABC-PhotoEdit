"""Live RGB histogram with highlight/shadow clipping indicators.

The histogram is the key teaching tool: it updates as sliders move and lights
up clipping triangles so a beginner can *see* why an adjustment matters.
"""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPolygonF
from PySide6.QtWidgets import QWidget


class HistogramWidget(QWidget):
    CLIP_THRESHOLD = 0.001  # >0.1% of pixels pegged at an extreme = clipping

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(140)
        self._hist = None          # (3, 256) float, normalized
        self._clip_low = False
        self._clip_high = False

    def set_image(self, rgb_uint8: np.ndarray | None) -> None:
        """Recompute the histogram from a rendered uint8 RGB array."""
        if rgb_uint8 is None or rgb_uint8.size == 0:
            self._hist = None
            self._clip_low = self._clip_high = False
            self.update()
            return

        flat = rgb_uint8.reshape(-1, 3)
        total = flat.shape[0]
        hist = np.empty((3, 256), dtype=np.float64)
        for c in range(3):
            h = np.bincount(flat[:, c], minlength=256)[:256]
            hist[c] = h

        # Clipping = significant pixel mass at the very ends (any channel).
        low_mass = hist[:, 0].sum() / (total * 3)
        high_mass = hist[:, 255].sum() / (total * 3)
        self._clip_low = low_mass > self.CLIP_THRESHOLD
        self._clip_high = high_mass > self.CLIP_THRESHOLD

        peak = hist.max()
        if peak > 0:
            # Log scaling keeps tall spikes from flattening the rest.
            hist = np.log1p(hist) / np.log1p(peak)
        self._hist = hist
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt signature)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        w = self.width()
        h = self.height()
        margin = 6
        tri = 12  # space reserved at bottom for clipping triangles
        plot_w = w - 2 * margin
        plot_h = h - 2 * margin - tri
        x0 = margin
        y0 = margin

        # Background — rounded card matching the panel surfaces.
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(13, 14, 18))
        p.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 10, 10)
        p.setPen(QColor(255, 255, 255, 22))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(x0, y0, plot_w, plot_h, 6, 6)

        if self._hist is not None:
            channel_colors = [
                QColor(255, 80, 80, 160),
                QColor(80, 220, 110, 160),
                QColor(90, 140, 255, 160),
            ]
            p.setRenderHint(QPainter.Antialiasing, True)
            old_comp = p.compositionMode()
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            for c in range(3):
                path = QPainterPath()
                path.moveTo(x0, y0 + plot_h)
                for i in range(256):
                    x = x0 + (i / 255.0) * plot_w
                    y = y0 + plot_h - self._hist[c, i] * plot_h
                    path.lineTo(x, y)
                path.lineTo(x0 + plot_w, y0 + plot_h)
                path.closeSubpath()
                p.fillPath(path, channel_colors[c])
            p.setCompositionMode(old_comp)

        # Clipping triangles, bottom-left (shadows) and bottom-right (highlights)
        ty = y0 + plot_h + 2
        self._draw_triangle(p, x0, ty, tri, left=True,
                            on=self._clip_low,
                            on_color=QColor(120, 160, 255))
        self._draw_triangle(p, x0 + plot_w - tri, ty, tri, left=False,
                            on=self._clip_high,
                            on_color=QColor(255, 180, 69))
        p.end()

    @staticmethod
    def _draw_triangle(p: QPainter, x: float, y: float, size: float,
                       left: bool, on: bool, on_color: QColor) -> None:
        if left:
            pts = [QPointF(x, y + size / 2),
                   QPointF(x + size, y),
                   QPointF(x + size, y + size)]
        else:
            pts = [QPointF(x + size, y + size / 2),
                   QPointF(x, y),
                   QPointF(x, y + size)]
        color = on_color if on else QColor(70, 70, 74)
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawPolygon(QPolygonF(pts))
