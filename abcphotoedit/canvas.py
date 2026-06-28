"""Image canvas: QGraphicsView with pan/zoom and a crop overlay layer.

Coordinates: the scene maps 1:1 to *proxy* pixels. The crop rectangle is
exposed to the rest of the app in **normalized 0..1** form so it survives the
proxy/full-res distinction.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QGraphicsItem,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
)

import numpy as np


def ndarray_to_qpixmap(rgb_uint8: np.ndarray) -> QPixmap:
    """Convert a contiguous (H, W, 3) uint8 array to a QPixmap."""
    arr = np.ascontiguousarray(rgb_uint8)
    h, w = arr.shape[:2]
    img = QImage(arr.data, w, h, 3 * w, QImage.Format_RGB888)
    return QPixmap.fromImage(img.copy())  # copy detaches from the numpy buffer


# Handle hit-test identifiers
_HANDLES = ("tl", "tr", "bl", "br", "t", "b", "l", "r", "move")


class CropOverlay(QGraphicsItem):
    """A draggable crop rectangle with 8 handles and optional aspect lock."""

    HANDLE_PX = 9     # half-size of a handle hit area, in *view* pixels
    EDGE_PX = 6

    def __init__(self, view: "ImageCanvas"):
        super().__init__()
        self._view = view
        self._rect = QRectF()          # in scene (proxy-pixel) coords
        self._bounds = QRectF()        # image bounds
        self._aspect: Optional[float] = None   # long/short, or None = free
        self._orientation: Optional[str] = None  # "landscape"/"portrait"/None=auto
        self._active_handle: Optional[str] = None
        self._drag_start = QPointF()
        self._rect_start = QRectF()
        self.setAcceptHoverEvents(True)
        self.setZValue(10)
        self.visible_crop = True

    # -- geometry -----------------------------------------------------------
    def set_bounds(self, rect: QRectF) -> None:
        self._bounds = QRectF(rect)
        if self._rect.isNull():
            self._rect = QRectF(rect)
        self.prepareGeometryChange()
        self.update()

    def set_rect(self, rect: QRectF) -> None:
        self.prepareGeometryChange()
        self._rect = QRectF(rect)
        self.update()

    def rect(self) -> QRectF:
        return QRectF(self._rect)

    def bounds(self) -> QRectF:
        return QRectF(self._bounds)

    def normalized_rect(self) -> Optional[tuple]:
        if self._bounds.isEmpty():
            return None
        bw, bh = self._bounds.width(), self._bounds.height()
        x = (self._rect.x() - self._bounds.x()) / bw
        y = (self._rect.y() - self._bounds.y()) / bh
        w = self._rect.width() / bw
        h = self._rect.height() / bh
        if w >= 0.999 and h >= 0.999 and x <= 0.001 and y <= 0.001:
            return None
        return (x, y, w, h)

    def set_aspect(self, aspect: Optional[float], reshape: bool = True) -> None:
        """Lock to aspect (long/short). Orientation matched to current rect.

        ``reshape`` snaps the current rect to the new ratio; pass ``False`` to
        only arm the lock for future drags (e.g. when re-entering the tab).
        """
        self._aspect = aspect
        if aspect is not None and reshape:
            self._apply_aspect_from_center()
            self._emit_change()

    def set_orientation(self, orientation: Optional[str], reshape: bool = True) -> None:
        """Force the crop to ``"landscape"`` / ``"portrait"`` (or ``None`` = auto).

        ``reshape`` flips the current ratio-locked rect to the new orientation.
        """
        self._orientation = orientation
        if self._aspect is not None and reshape:
            self._apply_aspect_from_center()
            self._emit_change()

    def _current_orientation_ratio(self) -> float:
        """Aspect to apply as width/height for the active orientation."""
        if self._aspect is None:
            return self._rect.width() / max(self._rect.height(), 1e-6)
        if self._orientation == "landscape":
            return self._aspect            # wide: width/height = long/short
        if self._orientation == "portrait":
            return 1.0 / self._aspect      # tall: width/height = short/long
        # Auto: follow the image's own orientation.
        portrait = self._bounds.height() > self._bounds.width()
        return (1.0 / self._aspect) if portrait else self._aspect

    def _apply_aspect_from_center(self) -> None:
        ratio = self._current_orientation_ratio()
        cx, cy = self._rect.center().x(), self._rect.center().y()
        # Fit the largest ratio-locked rect inside current rect.
        w = self._rect.width()
        h = w / ratio
        if h > self._rect.height():
            h = self._rect.height()
            w = h * ratio
        new = QRectF(cx - w / 2, cy - h / 2, w, h)
        self.set_rect(self._clamp(new))

    def reset_full(self) -> None:
        self.set_rect(QRectF(self._bounds))
        self._emit_change()

    # -- painting -----------------------------------------------------------
    def boundingRect(self) -> QRectF:  # noqa: N802
        return QRectF(self._bounds)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        if self._bounds.isEmpty():
            return
        painter.setRenderHint(QPainter.Antialiasing, True)
        r = self._rect

        # Dim everything outside the crop.
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 0, 0, 130))
        b = self._bounds
        painter.drawRect(QRectF(b.x(), b.y(), b.width(), r.top() - b.y()))
        painter.drawRect(QRectF(b.x(), r.bottom(), b.width(), b.bottom() - r.bottom()))
        painter.drawRect(QRectF(b.x(), r.top(), r.left() - b.x(), r.height()))
        painter.drawRect(QRectF(r.right(), r.top(), b.right() - r.right(), r.height()))

        scale = self._view_scale()
        pen = QPen(QColor(255, 255, 255), 1.2 / scale)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(r)

        # Rule-of-thirds guides.
        thin = QPen(QColor(255, 255, 255, 90), 0.8 / scale)
        painter.setPen(thin)
        for i in (1, 2):
            x = r.left() + r.width() * i / 3
            painter.drawLine(QPointF(x, r.top()), QPointF(x, r.bottom()))
            y = r.top() + r.height() * i / 3
            painter.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))

        # Handles.
        hs = self.HANDLE_PX / scale
        painter.setPen(QPen(QColor(20, 20, 20), 1.0 / scale))
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        for cx, cy in self._handle_centers().values():
            painter.drawRect(QRectF(cx - hs, cy - hs, 2 * hs, 2 * hs))

    def _view_scale(self) -> float:
        return max(self._view.transform().m11(), 1e-6)

    def _handle_centers(self) -> dict:
        r = self._rect
        return {
            "tl": (r.left(), r.top()),
            "tr": (r.right(), r.top()),
            "bl": (r.left(), r.bottom()),
            "br": (r.right(), r.bottom()),
            "t": (r.center().x(), r.top()),
            "b": (r.center().x(), r.bottom()),
            "l": (r.left(), r.center().y()),
            "r": (r.right(), r.center().y()),
        }

    # -- interaction --------------------------------------------------------
    def _hit_handle(self, pos: QPointF) -> Optional[str]:
        tol = self.HANDLE_PX / self._view_scale()
        for name, (cx, cy) in self._handle_centers().items():
            if abs(pos.x() - cx) <= tol and abs(pos.y() - cy) <= tol:
                return name
        if self._rect.contains(pos):
            return "move"
        return None

    def mousePressEvent(self, event):  # noqa: N802
        handle = self._hit_handle(event.pos())
        if handle is None:
            event.ignore()
            return
        self._active_handle = handle
        self._drag_start = event.pos()
        self._rect_start = QRectF(self._rect)
        event.accept()

    def mouseMoveEvent(self, event):  # noqa: N802
        if self._active_handle is None:
            event.ignore()
            return
        delta = event.pos() - self._drag_start
        if self._active_handle == "move":
            new = QRectF(self._rect_start)
            new.translate(delta)
            new = self._keep_inside(new)
        else:
            new = self._resize(self._rect_start, self._active_handle, delta)
        self.set_rect(new)
        self._emit_change()
        event.accept()

    def mouseReleaseEvent(self, event):  # noqa: N802
        self._active_handle = None
        self._emit_change()
        event.accept()

    def _resize(self, start: QRectF, handle: str, delta: QPointF) -> QRectF:
        left, top = start.left(), start.top()
        right, bottom = start.right(), start.bottom()
        dx, dy = delta.x(), delta.y()

        if "l" in handle:
            left += dx
        if "r" in handle:
            right += dx
        if "t" in handle:
            top += dy
        if "b" in handle:
            bottom += dy

        min_size = 16
        if right - left < min_size:
            if "l" in handle:
                left = right - min_size
            else:
                right = left + min_size
        if bottom - top < min_size:
            if "t" in handle:
                top = bottom - min_size
            else:
                bottom = top + min_size

        new = QRectF(QPointF(left, top), QPointF(right, bottom)).normalized()

        if self._aspect is not None:
            new = self._lock_aspect(new, handle)
        return self._clamp(new)

    def _lock_aspect(self, rect: QRectF, handle: str) -> QRectF:
        ratio = self._current_orientation_ratio()
        w = rect.width()
        h = w / ratio
        # Anchor the corner/edge opposite the one being dragged.
        if handle in ("tl", "l", "bl"):
            anchor_x = rect.right()
        else:
            anchor_x = rect.left()
        if handle in ("tl", "t", "tr"):
            anchor_y = rect.bottom()
        else:
            anchor_y = rect.top()

        left = anchor_x - w if anchor_x == rect.right() else anchor_x
        top = anchor_y - h if anchor_y == rect.bottom() else anchor_y
        return QRectF(left, top, w, h)

    def _clamp(self, rect: QRectF) -> QRectF:
        """Clamp a rect to bounds, preserving aspect if locked."""
        b = self._bounds
        rect = QRectF(rect)
        if self._aspect is None:
            if rect.left() < b.left():
                rect.setLeft(b.left())
            if rect.top() < b.top():
                rect.setTop(b.top())
            if rect.right() > b.right():
                rect.setRight(b.right())
            if rect.bottom() > b.bottom():
                rect.setBottom(b.bottom())
            return rect
        # Aspect-locked: shrink to fit while keeping ratio, then nudge inside.
        ratio = self._current_orientation_ratio()
        w = min(rect.width(), b.width())
        h = w / ratio
        if h > b.height():
            h = b.height()
            w = h * ratio
        rect = QRectF(rect.left(), rect.top(), w, h)
        return self._keep_inside(rect)

    def _keep_inside(self, rect: QRectF) -> QRectF:
        b = self._bounds
        rect = QRectF(rect)
        if rect.left() < b.left():
            rect.moveLeft(b.left())
        if rect.top() < b.top():
            rect.moveTop(b.top())
        if rect.right() > b.right():
            rect.moveRight(b.right())
        if rect.bottom() > b.bottom():
            rect.moveBottom(b.bottom())
        return rect

    def _emit_change(self) -> None:
        self._view.cropChanged.emit()


class ImageCanvas(QGraphicsView):
    """Center canvas: shows the rendered proxy, supports pan/zoom and crop."""

    cropChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.SmoothPixmapTransform, True)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setBackgroundBrush(QColor(11, 12, 16))
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setMinimumSize(400, 400)

        self._pixmap_item = QGraphicsPixmapItem()
        self._pixmap_item.setTransformationMode(Qt.SmoothTransformation)
        self._scene.addItem(self._pixmap_item)

        self.crop = CropOverlay(self)
        self._scene.addItem(self.crop)
        self.crop.hide()

        self._crop_mode = False
        self._has_image = False

    # -- image --------------------------------------------------------------
    def show_image(self, rgb_uint8: np.ndarray, fit: bool = False) -> None:
        """Display an RGB array, refitting only when its size changes.

        Slider drags pass the same-size pixels and keep the current zoom/pan;
        entering/leaving the crop preview changes the size and refits.
        """
        pix = ndarray_to_qpixmap(rgb_uint8)
        cur = self._pixmap_item.pixmap()
        same_size = (not cur.isNull()) and cur.size() == pix.size()
        self._pixmap_item.setPixmap(pix)
        if (not same_size) or (not self._has_image):
            bounds = QRectF(0, 0, pix.width(), pix.height())
            self._scene.setSceneRect(bounds)
            self.crop.set_bounds(bounds)
        first = not self._has_image
        self._has_image = True
        if fit or first or (not same_size):
            self.fit()

    # Backwards-compatible aliases.
    def set_image(self, rgb_uint8: np.ndarray, fit: bool = False) -> None:
        self.show_image(rgb_uint8, fit=fit)

    def update_pixmap(self, rgb_uint8: np.ndarray) -> None:
        self.show_image(rgb_uint8, fit=False)

    def fit(self) -> None:
        if self._has_image:
            self.fitInView(self._pixmap_item, Qt.KeepAspectRatio)

    def zoom_to_100(self) -> None:
        self.resetTransform()

    # -- crop mode ----------------------------------------------------------
    def set_crop_mode(self, on: bool) -> None:
        self._crop_mode = on
        self.crop.setVisible(on)
        self.setDragMode(
            QGraphicsView.NoDrag if on else QGraphicsView.ScrollHandDrag
        )

    def set_crop_aspect(self, aspect: Optional[float], reshape: bool = True) -> None:
        self.crop.set_aspect(aspect, reshape=reshape)

    def set_crop_orientation(self, orientation: Optional[str],
                             reshape: bool = True) -> None:
        self.crop.set_orientation(orientation, reshape=reshape)

    def reset_crop(self) -> None:
        self.crop.reset_full()

    def normalized_crop(self) -> Optional[tuple]:
        return self.crop.normalized_rect()

    def set_overlay_from_normalized(self, crop: Optional[tuple]) -> None:
        """Position the crop overlay from a normalized rect (state -> overlay)."""
        b = self.crop.bounds()
        if b.isEmpty():
            return
        if not crop:
            self.crop.set_rect(QRectF(b))
        else:
            x, y, w, h = crop
            self.crop.set_rect(QRectF(
                b.x() + x * b.width(), b.y() + y * b.height(),
                w * b.width(), h * b.height()))

    # -- zoom ---------------------------------------------------------------
    def wheelEvent(self, event):  # noqa: N802
        if not self._has_image:
            return
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        new_scale = self.transform().m11() * factor
        if 0.02 < new_scale < 40:
            self.scale(factor, factor)
