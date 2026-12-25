from __future__ import annotations

import struct
from pathlib import Path

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QSize, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from ..config.paths import app_icon_file, data_dir

_directory: Path | None = None
_color = "#dfe3e7"
_size = QSize(18, 18)


def set_directory(path) -> None:
    global _directory
    _directory = Path(path) if path else None


def set_color(color: str) -> None:
    global _color
    if color:
        _color = color


def available() -> bool:
    return _directory is not None and _directory.is_dir()


def icon(names: str | tuple[str, ...], color: str | None = None) -> QIcon | None:
    if isinstance(names, str):
        names = (names,)
    path = _find_any(names)
    if path is None:
        return None
    try:
        data = path.read_text(encoding="utf-8")
    except OSError:
        return None

    data = data.replace("currentColor", color or _color)
    renderer = QSvgRenderer(QByteArray(data.encode("utf-8")))
    if not renderer.isValid():
        return None

    pixmap = QPixmap(_size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


def icon_size() -> QSize:
    return _size


_ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def _scale_icon(image: QImage, size: int) -> QImage:
    current = image
    width = image.width()
    while width // 2 >= size:
        width //= 2
        current = current.scaled(
            width,
            width,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    if current.width() != size:
        current = current.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    return current.convertToFormat(QImage.Format.Format_ARGB32)


def _png_bytes(image: QImage) -> bytes:
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


def _bitmap_bytes(image: QImage) -> bytes:
    size = image.width()
    pixels = bytes(image.constBits())
    stride = image.bytesPerLine()
    xor = bytearray()
    and_mask = bytearray()
    mask_stride = ((size + 31) // 32) * 4
    for y in range(size - 1, -1, -1):
        row = pixels[y * stride : y * stride + size * 4]
        xor += row
        bits = bytearray(mask_stride)
        for x in range(size):
            if row[x * 4 + 3] < 128:
                bits[x // 8] |= 0x80 >> (x % 8)
        and_mask += bits
    header = struct.pack(
        "<IIIHHIIIIII",
        40,
        size,
        size * 2,
        1,
        32,
        0,
        len(xor) + len(and_mask),
        0,
        0,
        0,
        0,
    )
    return header + bytes(xor) + bytes(and_mask)


def _ico_ready(path: Path) -> bool:
    try:
        data = path.read_bytes()
    except OSError:
        return False
    if len(data) < 6:
        return False
    reserved, kind, count = struct.unpack_from("<HHH", data, 0)
    if reserved != 0 or kind != 1 or count != len(_ICO_SIZES):
        return False
    sizes = []
    for index in range(count):
        width, height = struct.unpack_from("<BB", data, 6 + index * 16)
        sizes.append((width or 256, height or 256))
    return sorted(width for width, _ in sizes) == list(_ICO_SIZES)


def ensure_ico() -> Path | None:
    png = app_icon_file()
    if not png.is_file():
        return None
    target = data_dir() / "app.ico"
    try:
        if (
            target.is_file()
            and target.stat().st_mtime >= png.stat().st_mtime
            and _ico_ready(target)
        ):
            return target

        image = QImage(str(png))
        if image.isNull():
            return None

        blobs = []
        for size in _ICO_SIZES:
            scaled = _scale_icon(image, size)
            data = _png_bytes(scaled) if size == 256 else _bitmap_bytes(scaled)
            if not data:
                return None
            blobs.append((size, data))

        header = struct.pack("<HHH", 0, 1, len(blobs))
        entries = bytearray()
        payload = bytearray()
        offset = 6 + 16 * len(blobs)
        for size, data in blobs:
            dimension = 0 if size == 256 else size
            entries += struct.pack(
                "<BBBBHHII", dimension, dimension, 0, 0, 1, 32, len(data), offset
            )
            payload += data
            offset += len(data)
        target.write_bytes(bytes(header) + bytes(entries) + bytes(payload))
        return target
    except (OSError, ValueError):
        return None


def _find_any(names: tuple[str, ...]) -> Path | None:
    for name in names:
        path = _find(name)
        if path is not None:
            return path
    return None


def _find(name: str) -> Path | None:
    if _directory is None or not _directory.is_dir():
        return None
    for path in _directory.glob(f"*/{name}.svg"):
        return path
    direct = _directory / f"{name}.svg"
    return direct if direct.is_file() else None
