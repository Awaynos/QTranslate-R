from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer

from ..config.paths import resource

_CHIP_IDS = {"google", "bing", "deepl", "yandex", "reverso"}
_ALIASES = {
    "system_tts": "system-tts",
    "google_tts": "google-tts",
    "csv_dict": "csv",
    "csv-dictionary": "csv",
}


def _normalize(provider_id: str) -> str:
    value = (provider_id or "").strip().lower().replace("_", "-")
    return _ALIASES.get(value, value)


@lru_cache(maxsize=256)
def provider_pixmap(provider_id: str, size: int = 20, scale: int = 2) -> QPixmap:
    key = _normalize(provider_id)
    path = resource("icons/providers") / f"{key}.svg"
    if not path.is_file():
        return QPixmap()
    try:
        renderer = QSvgRenderer(QByteArray(path.read_bytes()))
    except OSError:
        return QPixmap()
    if not renderer.isValid():
        return QPixmap()

    pixels = max(8, int(size)) * int(scale)
    image = QImage(pixels, pixels, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if key in _CHIP_IDS:
        inset = pixels * 0.03
        rect = QRectF(inset, inset, pixels - inset * 2, pixels - inset * 2)
        painter.setPen(QPen(QColor("#D7DDE8"), max(1.0, pixels * 0.018)))
        painter.setBrush(QColor("#F8FAFD"))
        painter.drawRoundedRect(rect, pixels * 0.22, pixels * 0.22)
        pad = pixels * 0.16
        painter.translate(pad, pad)
        renderer.render(painter, QRectF(0, 0, pixels - pad * 2, pixels - pad * 2))
    else:
        renderer.render(painter, QRectF(0, 0, pixels, pixels))
    painter.end()

    pixmap = QPixmap.fromImage(image)
    pixmap.setDevicePixelRatio(float(scale))
    return pixmap


def provider_icon(provider_id: str, size: int = 18) -> QIcon:
    pixmap = provider_pixmap(provider_id, size)
    return QIcon() if pixmap.isNull() else QIcon(pixmap)


def add_service_items(combo, options: list[tuple[str, str]], size: int = 18) -> None:
    for value, name in options:
        icon = provider_icon(value, size)
        if icon.isNull():
            combo.addItem(name, value)
        else:
            combo.addItem(icon, name, value)
