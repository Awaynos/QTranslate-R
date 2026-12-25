from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QAbstractButton, QWidget

from ..theme import active_palette


class Switch(QAbstractButton):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(30, 16)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(30, 16)

    def hitButton(self, position) -> bool:  # noqa: N802
        return self.rect().contains(position)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        colors = active_palette()
        if self.isChecked():
            track = QColor(colors["accent"])
            knob = QColor(colors["accent_text"])
        else:
            track = QColor(colors["border"])
            knob = QColor(colors["muted"])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track)
        painter.drawRoundedRect(QRectF(0, 1, 30, 14), 7, 7)
        x = 17 if self.isChecked() else 3
        painter.setBrush(knob)
        painter.drawEllipse(QRectF(x, 3, 10, 10))
        painter.end()
