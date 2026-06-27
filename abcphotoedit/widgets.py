"""Reusable widgets: a labelled slider with numeric readout + double-click reset."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from . import theme


class SectionHeader(QLabel):
    """A small, uppercase, dim section title (styled via QSS #sectionHeader).

    Stores its source text so it can be re-translated and re-uppercased when
    the language changes.
    """

    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self.setObjectName("sectionHeader")
        self.set_source(text)

    def set_source(self, text: str) -> None:
        self._source = text
        # .upper() uppercases Latin headers; non-Latin scripts are unaffected.
        self.setText(text.upper())


def section_header(text: str) -> SectionHeader:
    return SectionHeader(text)


class _ResettableSlider(QSlider):
    """A horizontal slider that resets to its default on double-click."""

    resetRequested = Signal()

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        self.resetRequested.emit()
        event.accept()


class _ClickableLabel(QLabel):
    """A label that emits on double-click (used to reset its slider)."""

    resetRequested = Signal()

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        self.resetRequested.emit()
        event.accept()


class LabeledSlider(QWidget):
    """Slider + title + numeric spinbox, all kept in sync.

    Values are floats. The integer slider works in steps of ``1/scale`` so a
    ``scale`` of 100 with range -3..3 gives smooth 0.01 EV steps.
    """

    valueChanged = Signal(float)

    def __init__(self, title: str, minimum: float, maximum: float,
                 default: float = 0.0, scale: float = 1.0, decimals: int = 0,
                 suffix: str = "", parent=None):
        super().__init__(parent)
        self._scale = scale
        self._default = default
        self._emit = True

        self.title = _ClickableLabel(title)
        self.title.setCursor(Qt.PointingHandCursor)

        self.spin = QDoubleSpinBox()
        self.spin.setObjectName("valueChip")   # mono amber chip, scales via QSS
        self.spin.setRange(minimum, maximum)
        self.spin.setDecimals(decimals)
        self.spin.setSingleStep(10 ** -decimals if decimals else 1)
        self.spin.setValue(default)
        self.spin.setSuffix(suffix)
        self.spin.setMinimumWidth(72)          # grows with font via sizeHint
        self.spin.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.spin.setAlignment(Qt.AlignRight)

        self.slider = _ResettableSlider(Qt.Horizontal)
        self.slider.setRange(round(minimum * scale), round(maximum * scale))
        self.slider.setValue(round(default * scale))

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(self.title)
        top.addStretch(1)
        top.addWidget(self.spin)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 2, 0, 2)
        root.setSpacing(2)
        root.addLayout(top)
        root.addWidget(self.slider)

        self.slider.valueChanged.connect(self._on_slider)
        self.spin.valueChanged.connect(self._on_spin)
        self.slider.resetRequested.connect(self.reset)
        self.title.resetRequested.connect(self.reset)

        self._title_tooltip = ""

    def set_label(self, text: str, tooltip: str = "") -> None:
        """Update the slider's display label and tooltip (for retranslation)."""
        self.title.setText(text)
        self._title_tooltip = tooltip
        self.title.setToolTip(tooltip)
        if tooltip:
            self.setToolTip(tooltip)

    def value(self) -> float:
        return self.spin.value()

    def set_value(self, v: float) -> None:
        self._emit = False
        self.spin.setValue(v)
        self.slider.setValue(round(v * self._scale))
        self._emit = True

    def reset(self) -> None:
        self.set_value(self._default)
        self.valueChanged.emit(self._default)

    def _on_slider(self, raw: int) -> None:
        if not self._emit:
            return
        v = raw / self._scale
        self._emit = False
        self.spin.setValue(v)
        self._emit = True
        self.valueChanged.emit(v)

    def _on_spin(self, v: float) -> None:
        if not self._emit:
            return
        self._emit = False
        self.slider.setValue(round(v * self._scale))
        self._emit = True
        self.valueChanged.emit(v)
