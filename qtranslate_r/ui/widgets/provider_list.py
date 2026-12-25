from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ...localization import tr
from ..provider_icons import provider_pixmap
from .toggle_switch import Switch


class ProviderList(QWidget):
    changed = Signal()

    def __init__(
        self,
        translators: list[tuple[str, str]],
        enabled_ids: list[str],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._rows: dict[str, tuple[QFrame, Switch]] = {}
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(2)

        for provider_id, name in translators:
            row = QFrame()
            row.setObjectName("ProviderRow")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(8, 5, 8, 5)
            row_layout.setSpacing(8)

            icon_label = QLabel()
            icon_label.setObjectName("ProviderIcon")
            icon_label.setFixedSize(22, 22)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pixmap = provider_pixmap(provider_id, 22)
            if not pixmap.isNull():
                icon_label.setPixmap(pixmap)
            else:
                icon_label.setObjectName("ProviderDot")
                icon_label.setFixedSize(8, 8)
            row_layout.addWidget(icon_label)

            label = QLabel(name)
            label.setObjectName("ProviderName")
            row_layout.addWidget(label, 1)

            switch = Switch()
            checked = provider_id in enabled_ids
            switch.setChecked(checked)
            row.setProperty("on", checked)
            switch.setToolTip(tr("provider.enable_tooltip", name=name))
            switch.toggled.connect(
                lambda value, pid=provider_id, widget=row: self._on_toggled(pid, value, widget)
            )
            row_layout.addWidget(switch, 0, Qt.AlignmentFlag.AlignRight)

            self._rows[provider_id] = (row, switch)
            self._layout.addWidget(row)

        self._layout.addStretch(1)

    def _on_toggled(self, provider_id: str, checked: bool, row: QFrame) -> None:
        row.setProperty("on", checked)
        row.style().unpolish(row)
        row.style().polish(row)
        row.update()
        self.changed.emit()

    def enabled_ids(self) -> list[str]:
        return [pid for pid, (_, switch) in self._rows.items() if switch.isChecked()]

    def set_enabled(self, enabled_ids: list[str]) -> None:
        for pid, (row, switch) in self._rows.items():
            switch.blockSignals(True)
            switch.setChecked(pid in enabled_ids)
            switch.blockSignals(False)
            row.setProperty("on", pid in enabled_ids)
            row.style().unpolish(row)
            row.style().polish(row)
        self.changed.emit()
