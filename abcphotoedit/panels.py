"""The three session panels: Adjust, Crop, Export.

All user-facing strings go through ``tr()`` and every panel has a
``retranslate()`` method so the language can be switched live.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from . import theme
from .edit_state import EditState
from .histogram import HistogramWidget
from .i18n import tr
from .presets import PRINT_PRESETS, TARGET_PPI, CropPreset
from .widgets import LabeledSlider, section_header

# Sentinel stored as the "Custom…" combo item's data.
_CUSTOM = "custom"


def _hint(text: str = "", name: str = "hint") -> QLabel:
    lab = QLabel(text)
    lab.setObjectName(name)
    lab.setWordWrap(True)
    return lab


def _divider() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setStyleSheet(f"color:{theme.HAIRLINE}; background:{theme.HAIRLINE}; max-height:1px;")
    return line


def _title(text: str) -> str:
    """Card title: uppercase Latin (no-op for other scripts)."""
    return text.upper()


# ==========================================================================
# Adjust
# ==========================================================================
class AdjustPanel(QWidget):
    changed = Signal()
    autoWbRequested = Signal()
    resetRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_raw = False
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        self.hist_header = section_header(tr("Histogram"))
        root.addWidget(self.hist_header)
        self.histogram = HistogramWidget()
        root.addWidget(self.histogram)

        self.reset_btn = QPushButton(_title(tr("Reset all")))
        self.reset_btn.setObjectName("primary")
        self.reset_btn.setMinimumHeight(30)
        root.addWidget(self.reset_btn)

        root.addWidget(_divider())

        self.exposure = LabeledSlider(tr("Exposure"), -3.0, 3.0, 0.0,
                                      scale=100, decimals=2, suffix=" EV")
        self.contrast = LabeledSlider(tr("Contrast"), -100, 100, 0, scale=1)
        root.addWidget(self.exposure)
        root.addWidget(self.contrast)
        root.addWidget(_divider())

        self.tonal_header = section_header(tr("Tonal range"))
        root.addWidget(self.tonal_header)
        self.white = LabeledSlider(tr("White"), -100, 100, 0)
        self.highlight = LabeledSlider(tr("Highlight"), -100, 100, 0)
        self.shadow = LabeledSlider(tr("Shadow"), -100, 100, 0)
        self.black = LabeledSlider(tr("Black"), -100, 100, 0)
        for s in (self.white, self.highlight, self.shadow, self.black):
            root.addWidget(s)
        root.addWidget(_divider())

        wb_head = QHBoxLayout()
        self.wb_header = section_header(tr("White balance"))
        wb_head.addWidget(self.wb_header)
        wb_head.addStretch(1)
        self.auto_wb_btn = QPushButton(tr("Auto WB"))
        self.auto_wb_btn.setObjectName("primary")
        self.auto_wb_btn.setMinimumHeight(26)
        wb_head.addWidget(self.auto_wb_btn)
        root.addLayout(wb_head)

        self.wb_hint = _hint("", "hintGood")
        root.addWidget(self.wb_hint)

        self.temp = LabeledSlider(tr("Temperature"), 2000, 12000, 6500,
                                  scale=1, suffix=" K")
        self.tint = LabeledSlider(tr("Tint"), -100, 100, 0)
        root.addWidget(self.temp)
        root.addWidget(self.tint)

        root.addStretch(1)

        for s in (self.exposure, self.contrast, self.white, self.highlight,
                  self.shadow, self.black, self.temp, self.tint):
            s.valueChanged.connect(lambda _v: self.changed.emit())
        self.auto_wb_btn.clicked.connect(self.autoWbRequested.emit)
        self.reset_btn.clicked.connect(self.resetRequested.emit)

        self.retranslate()

    def retranslate(self) -> None:
        self.hist_header.set_source(tr("Histogram"))
        self.tonal_header.set_source(tr("Tonal range"))
        self.wb_header.set_source(tr("White balance"))
        self.reset_btn.setText(_title(tr("Reset all")))
        self.reset_btn.setToolTip(tr("Clear every adjustment (keeps the crop)"))
        self.auto_wb_btn.setText(tr("Auto WB"))

        dbl = tr("Double-click to reset")
        self.exposure.set_label(tr("Exposure"), dbl)
        self.contrast.set_label(tr("Contrast"), dbl)
        self.white.set_label(tr("White"), dbl)
        self.highlight.set_label(tr("Highlight"), dbl)
        self.shadow.set_label(tr("Shadow"), dbl)
        self.black.set_label(tr("Black"), dbl)
        self.temp.set_label(tr("Temperature"), dbl)
        self.tint.set_label(tr("Tint"),
                            tr("Green ↔ Magenta  ·  double-click to reset"))
        self.set_raw(self._is_raw)

    def set_raw(self, is_raw: bool) -> None:
        self._is_raw = is_raw
        if is_raw:
            self.wb_hint.setText(tr("Full Kelvin white-balance control (RAW)."))
            self.wb_hint.setObjectName("hintGood")
        else:
            self.wb_hint.setText(tr(
                "Limited on JPG/PNG — WB is approximated on already-developed "
                "pixels, so recovery is partial."))
            self.wb_hint.setObjectName("hintWarn")
        _repolish(self.wb_hint)

    def apply_to_state(self, state: EditState) -> None:
        state.exposure_ev = self.exposure.value()
        state.contrast = self.contrast.value()
        state.white = self.white.value()
        state.highlight = self.highlight.value()
        state.shadow = self.shadow.value()
        state.black = self.black.value()
        state.temp_k = self.temp.value()
        state.tint = self.tint.value()

    def load_from_state(self, state: EditState) -> None:
        self.exposure.set_value(state.exposure_ev)
        self.contrast.set_value(state.contrast)
        self.white.set_value(state.white)
        self.highlight.set_value(state.highlight)
        self.shadow.set_value(state.shadow)
        self.black.set_value(state.black)
        self.temp.set_value(state.temp_k)
        self.tint.set_value(state.tint)

    def set_wb(self, temp_k: float, tint: float) -> None:
        self.temp.set_value(temp_k)
        self.tint.set_value(tint)
        self.changed.emit()


# ==========================================================================
# Crop
# ==========================================================================
class CropPanel(QWidget):
    modeChanged = Signal()
    presetChanged = Signal()
    orientationChanged = Signal()
    resetRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        self.intro = _hint("")
        root.addWidget(self.intro)

        self.mode_box = QGroupBox()
        mb = QVBoxLayout(self.mode_box)
        self.preset_mode = QRadioButton()
        self.pixel_mode = QRadioButton()
        self.preset_mode.setChecked(True)
        self.mode_group = QButtonGroup(self)
        self.mode_group.addButton(self.preset_mode)
        self.mode_group.addButton(self.pixel_mode)
        mb.addWidget(self.preset_mode)
        mb.addWidget(self.pixel_mode)
        root.addWidget(self.mode_box)

        self.preset_box = QGroupBox()
        pb = QVBoxLayout(self.preset_box)
        self.preset_combo = QComboBox()
        for p in PRINT_PRESETS:
            self.preset_combo.addItem(p.name, p)
        self.preset_combo.addItem("Custom…", _CUSTOM)   # text set in retranslate
        pb.addWidget(self.preset_combo)

        # Custom size: type any width × height (shown only when Custom selected).
        self.custom_box = QWidget()
        cbl = QVBoxLayout(self.custom_box)
        cbl.setContentsMargins(0, 4, 0, 0)
        cbl.setSpacing(4)
        self.custom_caption = QLabel()
        self.custom_caption.setObjectName("hint")
        self.custom_caption.setWordWrap(True)
        cbl.addWidget(self.custom_caption)
        crow = QHBoxLayout()
        self.custom_w = QDoubleSpinBox()
        self.custom_w.setRange(0.1, 100.0)
        self.custom_w.setDecimals(2)
        self.custom_w.setSingleStep(0.5)
        self.custom_w.setValue(6.0)
        self.custom_x = QLabel("×")
        self.custom_h = QDoubleSpinBox()
        self.custom_h.setRange(0.1, 100.0)
        self.custom_h.setDecimals(2)
        self.custom_h.setSingleStep(0.5)
        self.custom_h.setValue(4.0)
        self.custom_unit = QComboBox()
        self.custom_unit.addItem("in", 1.0)            # inches
        self.custom_unit.addItem("cm", 1.0 / 2.54)
        self.custom_unit.addItem("mm", 1.0 / 25.4)
        crow.addWidget(self.custom_w, 1)
        crow.addWidget(self.custom_x)
        crow.addWidget(self.custom_h, 1)
        crow.addWidget(self.custom_unit)
        cbl.addLayout(crow)
        pb.addWidget(self.custom_box)

        # Orientation: flip the preset ratio between landscape and portrait.
        self.orient_caption = QLabel()
        self.orient_caption.setObjectName("hint")
        pb.addWidget(self.orient_caption)
        orow = QHBoxLayout()
        self.landscape_btn = QRadioButton()
        self.portrait_btn = QRadioButton()
        self.landscape_btn.setChecked(True)
        self.orient_group = QButtonGroup(self)
        self.orient_group.addButton(self.landscape_btn)
        self.orient_group.addButton(self.portrait_btn)
        orow.addWidget(self.landscape_btn)
        orow.addWidget(self.portrait_btn)
        orow.addStretch(1)
        pb.addLayout(orow)
        root.addWidget(self.preset_box)

        self.read_box = QGroupBox()
        rb = QVBoxLayout(self.read_box)
        self.ratio_label = QLabel("—")
        self.dim_label = QLabel("—")
        self.ppi_label = QLabel("—")
        for w in (self.ratio_label, self.dim_label, self.ppi_label):
            w.setObjectName("mono")
            w.setWordWrap(True)
            rb.addWidget(w)
        root.addWidget(self.read_box)

        self.reset_btn = QPushButton()
        root.addWidget(self.reset_btn)
        root.addStretch(1)

        self.preset_mode.toggled.connect(self._on_mode)
        self.pixel_mode.toggled.connect(self._on_mode)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_combo)
        self.custom_w.valueChanged.connect(self._on_custom_changed)
        self.custom_h.valueChanged.connect(self._on_custom_changed)
        self.custom_unit.currentIndexChanged.connect(self._on_custom_changed)
        self.landscape_btn.toggled.connect(self._on_orientation)
        self.portrait_btn.toggled.connect(self._on_orientation)
        self.reset_btn.clicked.connect(self.resetRequested.emit)
        self.retranslate()
        self._on_mode()
        self._update_custom_visibility()

    def retranslate(self) -> None:
        self.intro.setText(tr(
            "Drag the handles on the image to set the crop. Switch between a "
            "print-aware preset (locked ratio + sharpness check) and free "
            "pixel mode."))
        self.mode_box.setTitle(_title(tr("Mode")))
        self.preset_mode.setText(tr("Preset (print-aware)"))
        self.pixel_mode.setText(tr("Pixel (free)"))
        self.preset_box.setTitle(_title(tr("Print size")))
        self.preset_combo.setItemText(self.preset_combo.count() - 1, tr("Custom…"))
        self.custom_caption.setText(tr("Type any width × height:"))
        self.custom_w.setToolTip(tr("Width"))
        self.custom_h.setToolTip(tr("Height"))
        self.orient_caption.setText(tr("Orientation:"))
        self.landscape_btn.setText(tr("Landscape"))
        self.portrait_btn.setText(tr("Portrait"))
        self.read_box.setTitle(_title(tr("Crop")))
        self.reset_btn.setText(tr("Reset crop"))
        self.reset_btn.setToolTip(tr("Reset the crop to the full image"))
        # Reset the static placeholders; live values are refreshed by the
        # window's _on_crop_changed after a retranslate.
        if self.ratio_label.text() in ("—", ""):
            self.ratio_label.setText(f"{tr('Aspect')}: —")
            self.dim_label.setText(f"{tr('Pixels')}: —")
            self.ppi_label.setText(f"{tr('Effective PPI')}: —")

    def is_preset_mode(self) -> bool:
        return self.preset_mode.isChecked()

    def current_preset(self):
        data = self.preset_combo.currentData()
        if data == _CUSTOM:
            return self._custom_preset()
        return data

    def _custom_preset(self) -> Optional[CropPreset]:
        """Build a CropPreset from the typed width × height (in inches)."""
        factor = self.custom_unit.currentData() or 1.0
        w_in = self.custom_w.value() * factor
        h_in = self.custom_h.value() * factor
        long_in, short_in = max(w_in, h_in), min(w_in, h_in)
        if short_in <= 0:
            return None
        return CropPreset(tr("Custom"), long_in, short_in)

    def _is_custom(self) -> bool:
        return self.preset_combo.currentData() == _CUSTOM

    def _update_custom_visibility(self) -> None:
        self.custom_box.setVisible(self.is_preset_mode() and self._is_custom())

    def _on_preset_combo(self, _index: int) -> None:
        self._update_custom_visibility()
        self.presetChanged.emit()

    def _on_custom_changed(self, *_) -> None:
        if self.is_preset_mode() and self._is_custom():
            self.presetChanged.emit()

    def orientation(self) -> str:
        return "landscape" if self.landscape_btn.isChecked() else "portrait"

    def set_orientation(self, orientation: str) -> None:
        """Set the orientation radios without emitting orientationChanged."""
        self.landscape_btn.blockSignals(True)
        self.portrait_btn.blockSignals(True)
        if orientation == "portrait":
            self.portrait_btn.setChecked(True)
        else:
            self.landscape_btn.setChecked(True)
        self.landscape_btn.blockSignals(False)
        self.portrait_btn.blockSignals(False)

    def _on_orientation(self, checked: bool) -> None:
        # Each radio toggle fires twice (off + on); act only on the new check.
        if checked:
            self.orientationChanged.emit()

    def _on_mode(self, *_):
        self.preset_box.setEnabled(self.is_preset_mode())
        self.ppi_label.setVisible(self.is_preset_mode())
        self._update_custom_visibility()
        self.modeChanged.emit()

    def update_readout(self, crop_w_px: int, crop_h_px: int,
                       ppi: Optional[float]) -> None:
        ratio = crop_w_px / crop_h_px if crop_h_px else 0
        self.ratio_label.setText(
            f"{tr('Aspect')}: {ratio:.3f}  ({crop_w_px}:{crop_h_px})")
        self.dim_label.setText(f"{tr('Pixels')}: {crop_w_px} × {crop_h_px}")
        self.ratio_label.setObjectName("mono")
        self.dim_label.setObjectName("mono")
        _repolish(self.ratio_label)
        _repolish(self.dim_label)
        if ppi is None:
            self.ppi_label.setText(f"{tr('Effective PPI')}: —")
            self.ppi_label.setObjectName("mono")
            _repolish(self.ppi_label)
            return
        if ppi >= TARGET_PPI:
            note, name = tr("sharp for print"), "valueGood"
        else:
            note, name = tr("may look soft in print (fine on screen)"), "valueWarn"
        self.ppi_label.setText(f"{tr('Effective PPI')}: {ppi:.0f}  — {note}")
        self.ppi_label.setObjectName(name)
        _repolish(self.ppi_label)


# ==========================================================================
# Export / Convert
# ==========================================================================
_FORMAT_HINT_KEYS = {
    "JPG": "Best for photo prints and sharing. 8-bit, sRGB embedded, DPI written.",
    "PNG": "Lossless. For graphics, screenshots, transparency. 8 or 16-bit.",
    "TIFF": "For further editing in Photoshop / design work. 8 or 16-bit.",
}

# Format-key → output details (shared by the Convert tab and the quick dialog).
_PILLOW_FORMAT = {"JPG": "JPEG", "PNG": "PNG", "TIFF": "TIFF"}
_EXTENSION = {"JPG": ".jpg", "PNG": ".png", "TIFF": ".tif"}
_SAVE_FILTER = {
    "JPG": "JPEG (*.jpg *.jpeg)",
    "PNG": "PNG (*.png)",
    "TIFF": "TIFF (*.tif *.tiff)",
}


def pillow_format(fmt: str) -> str:
    return _PILLOW_FORMAT[fmt]


def extension(fmt: str) -> str:
    return _EXTENSION[fmt]


def save_filter(fmt: str) -> str:
    return _SAVE_FILTER[fmt]


class ExportPanel(QWidget):
    exportRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        self.fmt_box = QGroupBox()
        fb = QVBoxLayout(self.fmt_box)
        self.format_combo = QComboBox()
        self.format_combo.addItems(["JPG", "PNG", "TIFF"])
        fb.addWidget(self.format_combo)
        self.format_hint = _hint("")
        fb.addWidget(self.format_hint)
        root.addWidget(self.fmt_box)

        self.depth_box = QGroupBox()
        db = QHBoxLayout(self.depth_box)
        self.depth8 = QRadioButton()
        self.depth16 = QRadioButton()
        self.depth8.setChecked(True)
        db.addWidget(self.depth8)
        db.addWidget(self.depth16)
        root.addWidget(self.depth_box)

        self.quality_box = QGroupBox()
        qbox = QVBoxLayout(self.quality_box)
        qrow = QHBoxLayout()
        self.quality = QSlider(Qt.Horizontal)
        self.quality.setRange(1, 100)
        self.quality.setValue(90)
        self.quality_label = QLabel("90")
        self.quality_label.setObjectName("qualityValue")
        self.quality_label.setFixedWidth(34)
        qrow.addWidget(self.quality)
        qrow.addWidget(self.quality_label)
        qbox.addLayout(qrow)
        self.quality_hint = _hint("")
        qbox.addWidget(self.quality_hint)
        root.addWidget(self.quality_box)

        self.tiff_box = QGroupBox()
        tb = QVBoxLayout(self.tiff_box)
        self.tiff_compression = QComboBox()
        self.tiff_compression.addItem("", "none")
        self.tiff_compression.addItem("", "tiff_lzw")
        self.tiff_compression.addItem("", "tiff_deflate")
        tb.addWidget(self.tiff_compression)
        root.addWidget(self.tiff_box)

        self.dpi_box = QGroupBox()
        pb = QVBoxLayout(self.dpi_box)
        dpi_row = QHBoxLayout()
        self.dpi = QSpinBox()
        self.dpi.setRange(72, 1200)
        self.dpi.setValue(300)
        dpi_row.addWidget(self.dpi)
        dpi_row.addStretch(1)
        pb.addLayout(dpi_row)
        self.dpi_hint = _hint("")
        pb.addWidget(self.dpi_hint)
        root.addWidget(self.dpi_box)

        self.export_btn = QPushButton()
        self.export_btn.setObjectName("primary")
        self.export_btn.setMinimumHeight(38)
        root.addWidget(self.export_btn)
        root.addStretch(1)

        self.format_combo.currentTextChanged.connect(self._on_format)
        self.quality.valueChanged.connect(
            lambda v: self.quality_label.setText(str(v)))
        self.export_btn.clicked.connect(self.exportRequested.emit)
        self.retranslate()
        self._on_format("JPG")

    def retranslate(self) -> None:
        self.fmt_box.setTitle(_title(tr("Format")))
        self.depth_box.setTitle(_title(tr("Bit depth")))
        self.depth8.setText(tr("8-bit"))
        self.depth16.setText(tr("16-bit"))
        self.quality_box.setTitle(_title(tr("JPG quality")))
        self.quality_hint.setText(tr(
            "Suggested: 90 — a good balance of quality and file size for "
            "prints and sharing."))
        self.tiff_box.setTitle(_title(tr("TIFF compression")))
        self.tiff_compression.setItemText(0, tr("None"))
        self.tiff_compression.setItemText(1, tr("LZW (lossless)"))
        self.tiff_compression.setItemText(2, tr("Deflate (lossless)"))
        self.dpi_box.setTitle(_title(tr("Print DPI")))
        self.dpi_hint.setText(tr(
            "Resolution metadata written into the file so the print size "
            "is honored."))
        self.export_btn.setText(tr("Convert image…"))
        self.export_btn.setToolTip(tr("Render the full-resolution image and save"))
        self.format_hint.setText(tr(_FORMAT_HINT_KEYS.get(self.format(), "")))

    def _on_format(self, fmt: str) -> None:
        self.format_hint.setText(tr(_FORMAT_HINT_KEYS.get(fmt, "")))
        is_jpg = fmt == "JPG"
        is_tiff = fmt == "TIFF"
        self.quality_box.setVisible(is_jpg)
        self.depth_box.setVisible(not is_jpg)
        self.tiff_box.setVisible(is_tiff)
        if is_jpg:
            self.depth8.setChecked(True)

    def format(self) -> str:
        return self.format_combo.currentText()

    def pillow_format(self) -> str:
        return pillow_format(self.format())

    def extension(self) -> str:
        return extension(self.format())

    def bit_depth(self) -> int:
        return 16 if (self.depth16.isChecked() and self.format() != "JPG") else 8

    def jpg_quality(self) -> int:
        return self.quality.value()

    def dpi_value(self) -> int:
        return self.dpi.value()

    def tiff_compression_value(self) -> Optional[str]:
        if self.format() != "TIFF":
            return None
        return self.tiff_compression.currentData()


def _repolish(w: QWidget) -> None:
    """Re-apply the stylesheet after an objectName change."""
    w.style().unpolish(w)
    w.style().polish(w)
    w.update()


class ExportOptionsDialog(QDialog):
    """Quick format chooser for the toolbar's 'Export current view' button.

    Lets the user pick JPG / PNG / TIFF (and JPG quality, or PNG/TIFF bit depth)
    at export time, so the toolbar export can convert to any format without
    visiting the Convert tab.
    """

    def __init__(self, parent=None, *, fmt: str = "JPG", quality: int = 90,
                 bit_depth: int = 8, tiff: str = "none"):
        super().__init__(parent)
        self.setWindowTitle(tr("Export current view"))
        self.setMinimumWidth(380)

        root = QVBoxLayout(self)
        root.setSpacing(8)

        root.addWidget(section_header(tr("Format")))
        self.format_combo = QComboBox()
        self.format_combo.addItems(["JPG", "PNG", "TIFF"])
        root.addWidget(self.format_combo)
        self.format_hint = _hint("")
        root.addWidget(self.format_hint)

        # JPG quality.
        self.quality_box = QWidget()
        qb = QVBoxLayout(self.quality_box)
        qb.setContentsMargins(0, 4, 0, 0)
        self.quality_header = section_header(tr("JPG quality"))
        qb.addWidget(self.quality_header)
        qrow = QHBoxLayout()
        self.quality = QSlider(Qt.Horizontal)
        self.quality.setRange(1, 100)
        self.quality.setValue(quality)
        self.quality_value = QLabel(str(quality))
        self.quality_value.setObjectName("qualityValue")
        self.quality_value.setFixedWidth(34)
        qrow.addWidget(self.quality)
        qrow.addWidget(self.quality_value)
        qb.addLayout(qrow)
        root.addWidget(self.quality_box)

        # PNG/TIFF bit depth.
        self.depth_box = QWidget()
        dbl = QVBoxLayout(self.depth_box)
        dbl.setContentsMargins(0, 4, 0, 0)
        self.depth_header = section_header(tr("Bit depth"))
        dbl.addWidget(self.depth_header)
        drow = QHBoxLayout()
        self.depth8 = QRadioButton(tr("8-bit"))
        self.depth16 = QRadioButton(tr("16-bit"))
        (self.depth16 if bit_depth == 16 else self.depth8).setChecked(True)
        drow.addWidget(self.depth8)
        drow.addWidget(self.depth16)
        dbl.addLayout(drow)
        root.addWidget(self.depth_box)

        # TIFF compression.
        self.tiff_box = QWidget()
        tbl = QVBoxLayout(self.tiff_box)
        tbl.setContentsMargins(0, 4, 0, 0)
        self.tiff_header = section_header(tr("TIFF compression"))
        tbl.addWidget(self.tiff_header)
        self.tiff_compression = QComboBox()
        self.tiff_compression.addItem(tr("None"), "none")
        self.tiff_compression.addItem(tr("LZW (lossless)"), "tiff_lzw")
        self.tiff_compression.addItem(tr("Deflate (lossless)"), "tiff_deflate")
        idx = max(0, self.tiff_compression.findData(tiff or "none"))
        self.tiff_compression.setCurrentIndex(idx)
        tbl.addWidget(self.tiff_compression)
        root.addWidget(self.tiff_box)

        root.addStretch(1)

        self.buttons = QDialogButtonBox()
        self.ok_btn = self.buttons.addButton(tr("Export"), QDialogButtonBox.AcceptRole)
        self.ok_btn.setObjectName("primary")
        self.buttons.addButton(tr("Cancel"), QDialogButtonBox.RejectRole)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons)

        self.format_combo.currentTextChanged.connect(self._on_format)
        self.quality.valueChanged.connect(
            lambda v: self.quality_value.setText(str(v)))
        self.format_combo.setCurrentText(fmt if fmt in ("JPG", "PNG", "TIFF") else "JPG")
        self._on_format(self.format())

    def _on_format(self, fmt: str) -> None:
        self.format_hint.setText(tr(_FORMAT_HINT_KEYS.get(fmt, "")))
        is_jpg = fmt == "JPG"
        is_tiff = fmt == "TIFF"
        self.quality_box.setVisible(is_jpg)
        self.depth_box.setVisible(not is_jpg)
        self.tiff_box.setVisible(is_tiff)

    # accessors (mirror ExportPanel)
    def format(self) -> str:
        return self.format_combo.currentText()

    def pillow_format(self) -> str:
        return pillow_format(self.format())

    def extension(self) -> str:
        return extension(self.format())

    def bit_depth(self) -> int:
        return 16 if (self.depth16.isChecked() and self.format() != "JPG") else 8

    def jpg_quality(self) -> int:
        return self.quality.value()

    def tiff_compression_value(self) -> Optional[str]:
        if self.format() != "TIFF":
            return None
        return self.tiff_compression.currentData()
