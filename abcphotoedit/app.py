"""Application entry point."""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from . import __app_name__, theme
from .main_window import MainWindow
from .resources import icon_path


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName(__app_name__)
    app.setOrganizationName("ABC")

    ic = icon_path()
    if os.path.exists(ic):
        app.setWindowIcon(QIcon(ic))

    theme.apply_palette(app)
    app.setFont(theme.app_font())
    app.setStyleSheet(theme.build_stylesheet())

    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
