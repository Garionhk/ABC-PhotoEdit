"""ABC-PhotoEdit main window — orchestrates canvas, panels, and workers."""

from __future__ import annotations

import os
from typing import Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QToolBar,
    QWidget,
)

from . import __app_name__, __version__, pipeline, theme
from .canvas import ImageCanvas
from .edit_state import EditState
from .i18n import LANGUAGES, get_language, set_language, tr
from .image_io import LoadedImage, supported_filter
from .panels import (
    AdjustPanel,
    CropPanel,
    ExportOptionsDialog,
    ExportPanel,
    extension as fmt_extension,
    pillow_format as fmt_pillow,
    save_filter as fmt_save_filter,
)
from .presets import effective_ppi
from .resources import icon_path
from .workers import DecodeWorker, ExportWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(__app_name__)
        self.resize(1280, 820)
        _ic = icon_path()
        if os.path.exists(_ic):
            self.setWindowIcon(QIcon(_ic))

        self.state = EditState()
        self.loaded: Optional[LoadedImage] = None
        self._showing_before = False
        self._decode_worker: Optional[DecodeWorker] = None
        self._export_worker: Optional[ExportWorker] = None
        self._progress: Optional[QProgressDialog] = None

        # Debounce timer so a fast slider drag coalesces into one render.
        self._render_timer = QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.setInterval(20)
        self._render_timer.timeout.connect(self._render_now)

        self._build_ui()
        self._build_toolbar()
        self._set_image_loaded(False)

    # ------------------------------------------------------------------ UI
    def _scrolled(self, panel: QWidget) -> QScrollArea:
        """Wrap a panel in a frameless vertical scroll area."""
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area.setWidget(panel)
        return area

    def _build_ui(self) -> None:
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.canvas = ImageCanvas()
        layout.addWidget(self.canvas, 1)

        self.tabs = QTabWidget()
        self.tabs.setFixedWidth(360)
        self.tabs.setTabPosition(QTabWidget.North)

        self.adjust_panel = AdjustPanel()
        self.crop_panel = CropPanel()
        self.export_panel = ExportPanel()
        self.tabs.addTab(self._scrolled(self.adjust_panel), tr("Adjust"))
        self.tabs.addTab(self._scrolled(self.crop_panel), tr("Crop"))
        self.tabs.addTab(self._scrolled(self.export_panel), tr("Convert"))
        layout.addWidget(self.tabs)

        self.setCentralWidget(central)

        # Wiring
        self.adjust_panel.changed.connect(self._schedule_render)
        self.adjust_panel.autoWbRequested.connect(self._auto_wb)
        self.adjust_panel.resetRequested.connect(self._reset_all)
        self.crop_panel.modeChanged.connect(self._sync_crop_mode)
        self.crop_panel.presetChanged.connect(self._sync_crop_preset)
        self.crop_panel.orientationChanged.connect(self._sync_crop_orientation)
        self.crop_panel.resetRequested.connect(self._reset_crop)
        self.export_panel.exportRequested.connect(self._convert)
        self.canvas.cropChanged.connect(self._on_crop_changed)
        self.tabs.currentChanged.connect(self._on_tab_changed)

        self.status = self.statusBar()
        self.status.showMessage(tr("Open an image to begin."))

    def _build_toolbar(self) -> None:
        tb = QToolBar("Main")
        tb.setMovable(False)
        self.addToolBar(tb)

        self.open_act = QAction("", self)
        self.open_act.setShortcut(QKeySequence.Open)
        self.open_act.triggered.connect(self._open)
        tb.addAction(self.open_act)

        self.reset_act = QAction("", self)
        self.reset_act.triggered.connect(self._reset_all)
        tb.addAction(self.reset_act)

        tb.addSeparator()

        self.before_btn = QPushButton()
        self.before_btn.setCheckable(False)
        self.before_btn.pressed.connect(self._before_on)
        self.before_btn.released.connect(self._before_off)
        tb.addWidget(self.before_btn)

        tb.addSeparator()
        self.fit_act = QAction("", self)
        self.fit_act.triggered.connect(self.canvas.fit)
        tb.addAction(self.fit_act)
        self.full_act = QAction("100%", self)
        self.full_act.triggered.connect(self.canvas.zoom_to_100)
        tb.addAction(self.full_act)

        tb.addSeparator()
        self.export_act = QAction("", self)
        self.export_act.setShortcut(QKeySequence("Ctrl+E"))
        self.export_act.triggered.connect(self._export_current_view)
        tb.addAction(self.export_act)
        export_btn = tb.widgetForAction(self.export_act)
        if export_btn is not None:
            export_btn.setObjectName("primary")

        spacer = QWidget()
        spacer.setSizePolicy(spacer.sizePolicy().horizontalPolicy().Expanding,
                             spacer.sizePolicy().verticalPolicy().Preferred)
        tb.addWidget(spacer)

        # --- Accessibility: text size + language selectors ---
        self.size_label = QLabel()
        tb.addWidget(self.size_label)
        self.size_combo = QComboBox()
        for key, scale in theme.SIZE_LEVELS:
            self.size_combo.addItem(key, scale)
        self.size_combo.setCurrentIndex(0)
        self.size_combo.currentIndexChanged.connect(self._on_size_changed)
        tb.addWidget(self.size_combo)

        self.lang_label = QLabel()
        tb.addWidget(self.lang_label)
        self.lang_combo = QComboBox()
        for name, code in LANGUAGES:
            self.lang_combo.addItem(name, code)
        cur = get_language()
        for i in range(self.lang_combo.count()):
            if self.lang_combo.itemData(i) == cur:
                self.lang_combo.setCurrentIndex(i)
                break
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)
        tb.addWidget(self.lang_combo)

        self._retranslate_toolbar()

    def _set_image_loaded(self, on: bool) -> None:
        for w in (self.reset_act, self.before_btn, self.fit_act,
                  self.full_act, self.export_act, self.tabs):
            w.setEnabled(on)

    # ----------------------------------------------------------------- Open
    def _open(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Open image"), "", supported_filter())
        if not path:
            return
        self.status.showMessage(
            tr("Decoding {name}…").format(name=os.path.basename(path)))
        self._progress = QProgressDialog(tr("Decoding image…"), "", 0, 0, self)
        self._progress.setCancelButton(None)
        self._progress.setWindowModality(Qt.WindowModal)
        self._progress.setMinimumDuration(0)
        self._progress.show()

        self._decode_worker = DecodeWorker(path)
        self._decode_worker.finished_ok.connect(self._on_decoded)
        self._decode_worker.failed.connect(self._on_decode_failed)
        self._decode_worker.start()

    def _on_decoded(self, loaded: LoadedImage) -> None:
        if self._progress:
            self._progress.close()
            self._progress = None
        self.loaded = loaded
        self.state.reset()
        self.adjust_panel.load_from_state(self.state)
        self.adjust_panel.set_raw(loaded.is_raw)
        self._set_image_loaded(True)
        self._showing_before = False

        self.setWindowTitle(f"{__app_name__} — {os.path.basename(loaded.path)}")
        self._render_now(fit=True)
        # Start with no crop (full image). Arm the aspect lock for the current
        # mode without snapping — a crop only appears once the user acts.
        self.canvas.reset_crop()
        self.state.crop = None
        # Default the crop orientation to the photo's own orientation.
        natural = "portrait" if loaded.height > loaded.width else "landscape"
        self.crop_panel.set_orientation(natural)
        self.canvas.set_crop_orientation(natural, reshape=False)
        if self.crop_panel.is_preset_mode():
            preset = self.crop_panel.current_preset()
            self.canvas.set_crop_aspect(
                preset.ratio if preset else None, reshape=False)
        else:
            self.canvas.set_crop_aspect(None, reshape=False)
        kind = tr("RAW") if loaded.is_raw else tr("image")
        self.status.showMessage(tr("Loaded {w}×{h} {kind} — original untouched.")
                                .format(w=loaded.width, h=loaded.height, kind=kind))

    def _on_decode_failed(self, msg: str) -> None:
        if self._progress:
            self._progress.close()
            self._progress = None
        QMessageBox.critical(self, tr("Could not open image"), msg)
        self.status.showMessage(tr("Open failed."))

    # --------------------------------------------------------------- Render
    def _schedule_render(self) -> None:
        if self.loaded:
            self._render_timer.start()

    def _panel_at(self, widget) -> QWidget:
        """Resolve the inner panel from a tab page (which is a scroll area)."""
        return widget.widget() if isinstance(widget, QScrollArea) else widget

    def _in_crop_mode(self) -> bool:
        return self._panel_at(self.tabs.currentWidget()) is self.crop_panel

    def _render_now(self, fit: bool = False) -> None:
        if not self.loaded:
            return
        if self._showing_before:
            state = self.state.neutral_copy()
        else:
            self.adjust_panel.apply_to_state(self.state)
            state = self.state
        rgb = pipeline.render_display(self.loaded.proxy_linear, state)

        # In the Crop tab we show the full frame with the draggable overlay; in
        # every other tab we show the *cropped* result so the crop is visible.
        if not self._in_crop_mode() and state.crop:
            rgb = pipeline.apply_crop(rgb, state.crop)

        self.canvas.show_image(rgb, fit=fit)
        self.adjust_panel.histogram.set_image(rgb)

    # -------------------------------------------------------------- Auto WB
    def _auto_wb(self) -> None:
        if not self.loaded:
            return
        temp, tint = pipeline.auto_wb(self.loaded.proxy_linear)
        self.adjust_panel.set_wb(temp, tint)
        self.status.showMessage(tr("Auto WB → {temp} K, tint {tint}")
                                .format(temp=f"{temp:.0f}", tint=f"{tint:+.0f}"))

    # ----------------------------------------------------------- Before/After
    def _before_on(self) -> None:
        if not self.loaded:
            return
        self._showing_before = True
        self._render_now()
        self.status.showMessage(tr("Showing BEFORE (original)"))

    def _before_off(self) -> None:
        if not self.loaded:
            return
        self._showing_before = False
        self._render_now()
        self.status.clearMessage()

    # ----------------------------------------------------------------- Reset
    def _reset_all(self) -> None:
        if not self.loaded:
            return
        crop = self.state.crop
        self.state.reset()
        self.state.crop = crop
        self.adjust_panel.load_from_state(self.state)
        self._render_now()
        self.status.showMessage(tr("All adjustments reset."))

    # ------------------------------------------------------------------ Crop
    def _on_tab_changed(self, index: int) -> None:
        is_crop = self._panel_at(self.tabs.widget(index)) is self.crop_panel
        self.canvas.set_crop_mode(is_crop)
        # Re-render: full frame (+overlay) in the Crop tab, cropped elsewhere.
        self._render_now(fit=True)
        if is_crop:
            if self.crop_panel.is_preset_mode():
                preset = self.crop_panel.current_preset()
                ratio = preset.ratio if preset else None
                self.canvas.set_crop_orientation(
                    self.crop_panel.orientation(), reshape=False)
                if self.state.crop is None:
                    # No crop yet: show a centred box at the preset ratio so the
                    # user has handles to drag.
                    self.canvas.set_overlay_from_normalized(None)
                    self.canvas.set_crop_aspect(ratio, reshape=True)
                else:
                    self.canvas.set_crop_aspect(ratio, reshape=False)
                    self.canvas.set_overlay_from_normalized(self.state.crop)
            else:
                self.canvas.set_crop_aspect(None, reshape=False)
                self.canvas.set_overlay_from_normalized(self.state.crop)
            self._on_crop_changed()

    def _sync_crop_mode(self) -> None:
        # Fired when the user toggles preset/pixel mode.
        if self.crop_panel.is_preset_mode():
            self._sync_crop_preset()
        else:
            self.canvas.set_crop_aspect(None, reshape=False)
            self._on_crop_changed()

    def _sync_crop_preset(self) -> None:
        # Fired when the user picks a print size (or switches to preset mode):
        # snap the crop to the new ratio in the chosen orientation.
        preset = self.crop_panel.current_preset()
        if preset is not None and self.crop_panel.is_preset_mode():
            self.canvas.set_crop_orientation(
                self.crop_panel.orientation(), reshape=False)
            self.canvas.set_crop_aspect(preset.ratio, reshape=True)
        self._on_crop_changed()

    def _sync_crop_orientation(self) -> None:
        # Fired when the user toggles Landscape / Portrait.
        if self.crop_panel.is_preset_mode():
            self.canvas.set_crop_orientation(
                self.crop_panel.orientation(), reshape=True)
        self._on_crop_changed()

    def _reset_crop(self) -> None:
        self.canvas.reset_crop()
        self._on_crop_changed()

    def _on_crop_changed(self) -> None:
        if not self.loaded:
            return
        norm = self.canvas.normalized_crop()
        self.state.crop = norm

        # Compute crop in *master* pixels for an honest readout.
        if norm:
            cw = max(1, round(norm[2] * self.loaded.width))
            ch = max(1, round(norm[3] * self.loaded.height))
        else:
            cw, ch = self.loaded.width, self.loaded.height

        ppi = None
        if self.crop_panel.is_preset_mode():
            preset = self.crop_panel.current_preset()
            if preset is not None:
                long_px = max(cw, ch)
                ppi = effective_ppi(long_px, preset)
        self.crop_panel.update_readout(cw, ch, ppi)

    # ---------------------------------------------------------------- Export
    def _capture_current_view(self) -> None:
        """Fold the current on-screen edits (adjustments + crop) into state.

        This is what makes Export produce exactly the view you see: the live
        slider values are applied, and the crop is taken from the overlay when
        the Crop tab is the live source (otherwise state.crop is already current).
        """
        self.adjust_panel.apply_to_state(self.state)
        if self._in_crop_mode():
            self.state.crop = self.canvas.normalized_crop()

    def _convert(self) -> None:
        """Convert tab button — export using the tab's format/quality controls."""
        if not self.loaded:
            QMessageBox.information(self, tr("No image"), tr("Open an image first."))
            return
        ep = self.export_panel
        self._do_export(ep.format(), ep.bit_depth(), ep.jpg_quality(),
                        ep.tiff_compression_value())

    def _export_current_view(self) -> None:
        """Toolbar button — pick a format/quality, then export the current view."""
        if not self.loaded:
            QMessageBox.information(self, tr("No image"), tr("Open an image first."))
            return
        ep = self.export_panel
        dlg = ExportOptionsDialog(
            self, fmt=ep.format(), quality=ep.jpg_quality(),
            bit_depth=ep.bit_depth(), tiff=ep.tiff_compression_value() or "none")
        if dlg.exec() != QDialog.Accepted:
            return
        self._do_export(dlg.format(), dlg.bit_depth(), dlg.jpg_quality(),
                        dlg.tiff_compression_value())

    def _do_export(self, fmt_key: str, bit_depth: int, quality: int,
                   tiff_compression) -> None:
        """Render the full-resolution current view and save it as ``fmt_key``."""
        # Capture the current view first so the suggested name and the rendered
        # result both reflect exactly what's on screen.
        self._capture_current_view()

        suggested = os.path.splitext(os.path.basename(self.loaded.path))[0]
        suggested += "_edited" + fmt_extension(fmt_key)
        start_dir = os.path.join(os.path.dirname(self.loaded.path), suggested)

        out_path, _ = QFileDialog.getSaveFileName(
            self, tr("Export image"), start_dir, fmt_save_filter(fmt_key))
        if not out_path:
            return

        self._progress = QProgressDialog(
            tr("Rendering full-resolution export…"), "", 0, 0, self)
        self._progress.setCancelButton(None)
        self._progress.setWindowModality(Qt.WindowModal)
        self._progress.setMinimumDuration(0)
        self._progress.show()

        self._export_worker = ExportWorker(
            self.loaded, self.state, out_path,
            fmt_pillow(fmt_key), bit_depth, quality,
            self.export_panel.dpi_value(), tiff_compression)
        self._export_worker.finished_ok.connect(self._on_exported)
        self._export_worker.failed.connect(self._on_export_failed)
        self._export_worker.start()

    def _on_exported(self, path: str) -> None:
        if self._progress:
            self._progress.close()
            self._progress = None
        self.status.showMessage(tr("Exported → {path}").format(path=path))
        QMessageBox.information(
            self, tr("Export complete"),
            tr("Saved:\n{path}\n\nOriginal file unchanged.").format(path=path))

    def _on_export_failed(self, msg: str) -> None:
        if self._progress:
            self._progress.close()
            self._progress = None
        QMessageBox.critical(self, tr("Export failed"), msg)
        self.status.showMessage(tr("Export failed."))

    # ---------------------------------------------------- Settings (size/lang)
    def _retranslate_toolbar(self) -> None:
        self.open_act.setText(tr("Open…"))
        self.reset_act.setText(tr("Reset all"))
        self.before_btn.setText(tr("Hold for Before"))
        self.fit_act.setText(tr("Fit"))
        self.export_act.setText(tr("Export current view…"))
        self.export_act.setToolTip(tr(
            "Export the current view — all adjustments and the crop — "
            "at full resolution, using the Export tab's format settings."))
        self.size_label.setText("  " + tr("Font Size") + ": ")
        self.lang_label.setText("   " + tr("Language") + ": ")
        # Size level names are translatable; refresh without firing signals.
        self.size_combo.blockSignals(True)
        for i, (key, _scale) in enumerate(theme.SIZE_LEVELS):
            self.size_combo.setItemText(i, tr(key))
        self.size_combo.blockSignals(False)

    def _retranslate_all(self) -> None:
        self._retranslate_toolbar()
        self.tabs.setTabText(0, tr("Adjust"))
        self.tabs.setTabText(1, tr("Crop"))
        self.tabs.setTabText(2, tr("Convert"))
        self.adjust_panel.retranslate()
        self.crop_panel.retranslate()
        self.export_panel.retranslate()
        # Refresh the live crop readout in the new language.
        if self.loaded:
            self._on_crop_changed()

    def _on_size_changed(self, index: int) -> None:
        scale = self.size_combo.itemData(index)
        if scale is None:
            return
        theme.set_scale(float(scale))
        app = QApplication.instance()
        app.setFont(theme.app_font())
        app.setStyleSheet(theme.build_stylesheet())
        # Give the side panel more room at larger text sizes.
        self.tabs.setFixedWidth(theme.px(360))
        if self.loaded:
            self.adjust_panel.histogram.update()

    def _on_language_changed(self, index: int) -> None:
        code = self.lang_combo.itemData(index)
        if not code:
            return
        set_language(code)
        self._retranslate_all()
