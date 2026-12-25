from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QGuiApplication, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import __app_name__
from ..config.paths import app_icon_file
from ..domain.language import AUTO, language_name
from ..domain.models import TranslationResult
from ..localization import tr
from ..platform import window as platform_window
from .sizing import lock_button_widths

_WIDTH = 440
_MAX_BODY = 360


def _cursor_point() -> QPoint:
    position = platform_window.cursor_position()
    if position is None:
        return QCursor.pos()
    return QPoint(*position)


def _preview(text: str, limit: int = 140) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "\u2026"


class QuickTranslatePopup(QWidget):
    speakRequested = Signal(str, str)

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(_WIDTH)
        self.setWindowTitle("QTranslate Popup")
        self._pinned = False
        self._result: TranslationResult | None = None
        self._source_text = ""
        self._language = "en"
        self._anchor: QPoint | None = None
        self._dismissed = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setObjectName("Card")
        outer.addWidget(card)

        inner = QVBoxLayout(card)
        inner.setContentsMargins(14, 12, 14, 12)
        inner.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(6)
        icon_path = app_icon_file()
        if icon_path.is_file():
            logo = QLabel()
            logo.setPixmap(
                QPixmap(str(icon_path)).scaled(
                    18,
                    18,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            header.addWidget(logo)
        title = QLabel(__app_name__)
        title.setObjectName("CardTitle")
        header.addWidget(title)
        self._detected = QLabel()
        self._detected.setObjectName("Detected")
        header.addWidget(self._detected)
        header.addStretch(1)

        self._pin_button = QPushButton("\u2b50")
        self._pin_button.setObjectName("Copy")
        self._pin_button.setToolTip(tr("popup.pin"))
        self._pin_button.clicked.connect(self._toggle_pin)
        header.addWidget(self._pin_button)

        close_button = QPushButton("\u2715")
        close_button.setObjectName("Copy")
        close_button.setToolTip(tr("popup.close"))
        close_button.clicked.connect(self._dismiss)
        header.addWidget(close_button)
        inner.addLayout(header)

        self._source = QLabel()
        self._source.setObjectName("CardMeta")
        self._source.setWordWrap(True)
        inner.addWidget(self._source)

        self._body = QLabel()
        self._body.setObjectName("CardBody")
        self._body.setWordWrap(True)
        self._body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self._body_scroll = QScrollArea()
        self._body_scroll.setObjectName("CardScroll")
        self._body_scroll.setWidgetResizable(True)
        self._body_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._body_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._body_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._body_scroll.setStyleSheet(
            "QScrollArea{background:transparent;border:none;}"
            "QScrollArea > QWidget > QWidget{background:transparent;}"
        )
        self._body_scroll.setWidget(self._body)
        inner.addWidget(self._body_scroll)

        footer = QHBoxLayout()
        footer.addStretch(1)
        self._speak_button = QPushButton(tr("popup.speak"))
        self._speak_button.setObjectName("Copy")
        self._speak_button.clicked.connect(self._speak)
        footer.addWidget(self._speak_button)

        self._copy_button = QPushButton(tr("popup.copy"))
        self._copy_button.setObjectName("Copy")
        self._copy_button.clicked.connect(self._copy)
        footer.addWidget(self._copy_button)
        inner.addLayout(footer)

        lock_button_widths(self)


    def show_loading(self, source_text: str) -> None:
        self._result = None
        self._source_text = source_text
        self._dismissed = False
        self._anchor = None
        self._detected.setText("")
        self._source.setText(_preview(source_text))
        self._body.setObjectName("CardMeta")
        self._body.setText(tr("popup.translating"))
        self._restyle_body()
        self._copy_button.setEnabled(False)
        self._show_near_cursor()

    def show_result(self, result: TranslationResult, language: str = "en") -> None:
        if self._dismissed:
            return
        self._result = result
        self._language = language
        self._detected.setText(
            tr("results.detected", language=language_name(result.detected_source))
            if result.detected_source and result.detected_source != AUTO
            else ""
        )
        self._body.setObjectName("CardBody" if result.ok else "CardError")
        self._body.setText(result.text if result.ok else (result.error or tr("errors.empty_response")))
        self._restyle_body()
        self._copy_button.setEnabled(result.ok)
        self._show_near_cursor()

    def show_error(self, message: str) -> None:
        if self._dismissed:
            return
        self._result = None
        self._detected.setText("")
        self._source.setText("")
        self._body.setObjectName("CardError")
        self._body.setText(message)
        self._restyle_body()
        self._copy_button.setEnabled(False)
        self._show_near_cursor()


    def _restyle_body(self) -> None:
        self._body.style().unpolish(self._body)
        self._body.style().polish(self._body)

    def _fit_body(self) -> None:
        width = _WIDTH - 42
        self._body.setFixedWidth(width)
        height = self._body.heightForWidth(width)
        if height <= 0:
            height = self._body.sizeHint().height()
        self._body_scroll.setFixedHeight(min(max(height, 24), _MAX_BODY))
        self._body_scroll.verticalScrollBar().setValue(0)

    def _show_near_cursor(self) -> None:
        self._fit_body()
        self.adjustSize()
        if self._anchor is None:
            self._anchor = _cursor_point()
        pos = self._anchor
        screen = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        x = min(max(pos.x() + 14, area.left()), area.right() - self.width())
        y = min(max(pos.y() + 14, area.top()), area.bottom() - self.height())
        was_visible = self.isVisible()
        self.move(x, y)
        if not was_visible:
            self.show()
            self.raise_()
            self.activateWindow()
            QTimer.singleShot(30, lambda: platform_window.move_window("QTranslate Popup", x, y))

    def _dismiss(self) -> None:
        self._dismissed = True
        self._anchor = None
        self.hide()

    def event(self, event) -> bool:
        if (
            event.type() == QEvent.Type.WindowDeactivate
            and self.isVisible()
            and not self._pinned
        ):
            self._dismiss()
        return super().event(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802 — метод Qt
        if event.key() == Qt.Key.Key_Escape:
            self._dismiss()
            return
        super().keyPressEvent(event)

    def _toggle_pin(self) -> None:
        self._pinned = not self._pinned
        self._pin_button.setText("\U0001f4cc" if self._pinned else "\u2b50")
        self._pin_button.setToolTip(tr("popup.unpin") if self._pinned else tr("popup.pin"))

    def _copy(self) -> None:
        if self._result is not None and self._result.ok:
            QGuiApplication.clipboard().setText(self._result.text)

    def _speak(self) -> None:
        if self._result is not None and self._result.ok:
            self.speakRequested.emit(self._result.text, self._language)
        elif self._source_text:
            self.speakRequested.emit(self._source_text, self._language)
