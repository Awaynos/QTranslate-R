from __future__ import annotations

from PySide6.QtGui import QCursor


def start_system_move(window) -> bool:
    handle = window.windowHandle()
    if handle is None:
        return False
    try:
        return bool(handle.startSystemMove())
    except (AttributeError, RuntimeError):
        return False


def start_system_resize(window, edges) -> bool:
    handle = window.windowHandle()
    if handle is None:
        return False
    try:
        return bool(handle.startSystemResize(edges))
    except (AttributeError, RuntimeError):
        return False


def apply_window_icon(window, ico) -> None:
    pass


def enable_native_resize(window) -> None:
    pass


def native_event(window, event_type, message):
    return None


def cursor_position() -> tuple[int, int] | None:
    point = QCursor.pos()
    return (point.x(), point.y())


def move_window(title: str, x: int, y: int) -> bool:
    return False
