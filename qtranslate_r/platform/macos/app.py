from __future__ import annotations

from PySide6.QtGui import QGuiApplication

from ... import __app_name__


def set_taskbar_identity() -> None:
    app = QGuiApplication.instance()
    if app is not None:
        app.setApplicationDisplayName(__app_name__)
