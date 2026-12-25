from __future__ import annotations

from PySide6.QtWidgets import QPushButton, QWidget


def lock_button_widths(root: QWidget) -> None:
    for button in root.findChildren(QPushButton):
        hint = button.sizeHint().width()
        if hint > button.minimumWidth():
            # иначе текст кнопки обрезается
            button.setMinimumWidth(hint)
