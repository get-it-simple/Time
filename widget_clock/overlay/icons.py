from PySide6.QtCore import QEvent, QPoint, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QCheckBox, QToolButton, QToolTip

from widget_clock.paths import resource_path

ICON_NAMES = ("logo", "settings", "close", "toggle_on", "toggle_off", "dropdown_arrow")

_icon_cache: dict[str, QIcon] = {}


def clear_caches() -> None:
    _icon_cache.clear()


def icon_path(name: str) -> str:
    return str(resource_path("resources", "icons", f"{name}.svg"))


def load_icon(name: str) -> QIcon:
    if name not in _icon_cache:
        _icon_cache[name] = QIcon(icon_path(name))
    return _icon_cache[name]


def toggle_switch_style(object_name: str, scale: float = 1.0) -> str:
    off_path = icon_path("toggle_off").replace("\\", "/")
    on_path = icon_path("toggle_on").replace("\\", "/")
    return f"""
QCheckBox#{object_name}::indicator {{
    width: {round(36 * scale)}px;
    height: {round(20 * scale)}px;
    image: url({off_path});
}}
QCheckBox#{object_name}::indicator:checked {{
    image: url({on_path});
}}
"""


class DelayedTooltipButton(QToolButton):
    def __init__(self, parent=None, tooltip_delay_ms: int = 500) -> None:
        super().__init__(parent)
        self._tooltip_delay_ms = tooltip_delay_ms

    def set_tooltip_delay_ms(self, delay_ms: int) -> None:
        self._tooltip_delay_ms = delay_ms

    def event(self, event):
        if event.type() == QEvent.Type.ToolTip:
            global_pos = event.globalPos()
            QTimer.singleShot(self._tooltip_delay_ms, lambda: self._show_tooltip(global_pos))
            return True
        return super().event(event)

    def _show_tooltip(self, global_pos: QPoint) -> None:
        if self.underMouse() and self.toolTip():
            QToolTip.showText(global_pos, self.toolTip(), self)


class DelayedTooltipCheckBox(QCheckBox):
    def __init__(self, parent=None, tooltip_delay_ms: int = 500) -> None:
        super().__init__(parent)
        self._tooltip_delay_ms = tooltip_delay_ms

    def set_tooltip_delay_ms(self, delay_ms: int) -> None:
        self._tooltip_delay_ms = delay_ms

    def event(self, event):
        if event.type() == QEvent.Type.ToolTip:
            global_pos = event.globalPos()
            QTimer.singleShot(self._tooltip_delay_ms, lambda: self._show_tooltip(global_pos))
            return True
        return super().event(event)

    def _show_tooltip(self, global_pos: QPoint) -> None:
        if self.underMouse() and self.toolTip():
            QToolTip.showText(global_pos, self.toolTip(), self)
