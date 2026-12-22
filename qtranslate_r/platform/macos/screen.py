from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtGui import QImage

_CAPTURE_TIMEOUT = 10


def _capture_with_screencapture(rect) -> QImage:
    executable = shutil.which("screencapture")
    if executable is None:
        return QImage()

    handle, name = tempfile.mkstemp(suffix=".png")
    os.close(handle)
    path = Path(name)
    geometry = f"{rect.x()},{rect.y()},{max(1, rect.width())},{max(1, rect.height())}"
    try:
        result = subprocess.run(
            [executable, "-x", "-R", geometry, "-t", "png", str(path)],
            capture_output=True,
            timeout=_CAPTURE_TIMEOUT,
            check=False,
        )
        if result.returncode != 0 or not path.is_file():
            return QImage()
        return QImage(str(path))
    except (OSError, subprocess.TimeoutExpired):
        return QImage()
    finally:
        try:
            path.unlink()
        except OSError:
            pass


def capture_region(screen, rect) -> QImage:
    if screen is not None:
        geometry = screen.geometry()
        image = screen.grabWindow(0).toImage()
        if not image.isNull():
            scale_x = image.width() / max(1, geometry.width())
            scale_y = image.height() / max(1, geometry.height())
            x = round((rect.x() - geometry.x()) * scale_x)
            y = round((rect.y() - geometry.y()) * scale_y)
            width = round(rect.width() * scale_x)
            height = round(rect.height() * scale_y)
            cropped = image.copy(x, y, max(1, width), max(1, height))
            if not cropped.isNull():
                return cropped
    return _capture_with_screencapture(rect)


def has_region_selection() -> bool:
    return False


def select_region() -> tuple[int, int, int, int] | None:
    return None
