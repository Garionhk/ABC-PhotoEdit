"""Background workers — heavy decode and export run off the UI thread."""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from . import image_io, pipeline
from .edit_state import EditState
from .image_io import LoadedImage


class DecodeWorker(QThread):
    """Decode an image file into a working master without blocking the UI."""

    finished_ok = Signal(object)   # LoadedImage
    failed = Signal(str)

    def __init__(self, path: str):
        super().__init__()
        self.path = path

    def run(self) -> None:
        try:
            loaded = image_io.load_image(self.path)
            self.finished_ok.emit(loaded)
        except Exception as exc:  # noqa: BLE001 - surface message to the user
            self.failed.emit(str(exc))


class ExportWorker(QThread):
    """Run the full-res pipeline render + encode on a worker thread."""

    finished_ok = Signal(str)      # output path
    failed = Signal(str)

    def __init__(self, loaded: LoadedImage, state: EditState, out_path: str,
                 fmt: str, bit_depth: int, quality: int, dpi: int,
                 tiff_compression: str | None):
        super().__init__()
        self.loaded = loaded
        self.state = state.copy()
        self.out_path = out_path
        self.fmt = fmt
        self.bit_depth = bit_depth
        self.quality = quality
        self.dpi = dpi
        self.tiff_compression = tiff_compression

    def run(self) -> None:
        try:
            rgb = pipeline.render_export(
                self.loaded.master_linear, self.state, bit_depth=self.bit_depth
            )
            image_io.export_image(
                rgb, self.out_path, self.fmt,
                quality=self.quality, dpi=self.dpi,
                tiff_compression=self.tiff_compression,
            )
            self.finished_ok.emit(self.out_path)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))
