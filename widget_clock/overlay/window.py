import ctypes
import sys
from ctypes import wintypes
from datetime import datetime

from PySide6.QtCore import QSize, Qt, QTime, QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLayout, QVBoxLayout, QWidget

from widget_clock import __version__
from widget_clock.clock.format import format_date, format_time
from widget_clock.i18n import t
from widget_clock.overlay.icons import DelayedTooltipButton, load_icon
from widget_clock.overlay.win_effects import WM_DWMCOLORIZATIONCOLORCHANGED, apply_acrylic_effect, get_accent_color
from widget_clock.settings.store import SettingsStore

GEOMETRY_SAVE_DELAY_MS = 300
WARM_UP_HIDE_DELAY_MS = 150
WARM_UP_RESHOW_DELAY_MS = 100

BASE_FONT_PX = 13
BASE_ICON_PX = 16
BASE_TITLE_LOGO_PX = 28
BASE_TITLE_FONT_PX = 17
BASE_VERSION_FONT_PX = 11
BASE_DATE_FONT_PX = 18
BASE_TIME_FONT_PX = 36
BASE_MIN_WIDTH_PX = 220


def background_style(scale: float, accent_color: str, transparent: bool = True) -> str:
    font_px = round(BASE_FONT_PX * scale)
    title_font_px = round(BASE_TITLE_FONT_PX * scale)
    version_font_px = round(BASE_VERSION_FONT_PX * scale)
    date_font_px = round(BASE_DATE_FONT_PX * scale)
    time_font_px = round(BASE_TIME_FONT_PX * scale)
    control_radius = round(8 * scale)
    background_color = "rgba(32, 32, 32, 140)" if transparent else "rgb(32, 32, 32)"
    return f"""
#background {{
    background-color: {background_color};
    border: 1px solid {accent_color};
    border-radius: 8px;
    font-size: {font_px}px;
}}
#background #titleName {{
    font-size: {title_font_px}px;
    font-weight: 600;
    color: #f2f2f5;
}}
#background #titleVersion {{
    font-size: {version_font_px}px;
    color: #9a9a9a;
}}
#background #titleBar QToolButton {{
    background: rgba(255, 255, 255, 12);
    border: none;
    border-radius: {control_radius}px;
    padding: {round(6 * scale)}px;
}}
#background #titleBar QToolButton:hover {{
    background: rgba(255, 255, 255, 22);
}}
#background #dateLabel {{
    font-size: {date_font_px}px;
    color: #f2f2f5;
}}
#background #timeLabel {{
    font-size: {time_font_px}px;
    font-weight: 600;
    color: #f2f2f5;
}}
"""


class _TitleBar(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._drag_offset = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.window().pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)


class OverlayWindow(QWidget):
    visibility_changed = Signal(bool)
    settings_requested = Signal()

    def __init__(self, settings: SettingsStore, parent=None) -> None:
        super().__init__(parent)
        self._settings = settings

        self.setWindowTitle(t("widget_clock_title"))
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._accent_color = get_accent_color()
        self._build_ui()
        self._restore_position()
        self.apply_scale()
        apply_acrylic_effect(self, self._settings.get_transparency_enabled())

        self._geometry_save_timer = QTimer(self)
        self._geometry_save_timer.setSingleShot(True)
        self._geometry_save_timer.timeout.connect(self._save_position)

        self._tick_timer = QTimer(self)
        self._tick_timer.setSingleShot(True)
        self._tick_timer.timeout.connect(self._tick)

        if sys.platform == "win32":
            self.warm_up_acrylic()

    def warm_up_acrylic(self, reshow: bool = False) -> None:
        visible_on_start = self._settings.get_overlay_geometry()["visible_on_start"]
        self.show()
        QTimer.singleShot(WARM_UP_HIDE_DELAY_MS, self.close)
        if reshow and visible_on_start:
            QTimer.singleShot(WARM_UP_HIDE_DELAY_MS + WARM_UP_RESHOW_DELAY_MS, self.show)

    def _build_ui(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)

        background = QFrame(self)
        background.setObjectName("background")
        outer_layout.addWidget(background)
        self._background = background

        layout = QVBoxLayout(background)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        title_bar = self._build_title_bar(background)
        layout.addWidget(title_bar)

        clock_container = QWidget(background)
        clock_container.setObjectName("clockContainer")
        self._clock_layout = QVBoxLayout(clock_container)

        self._date_label = QLabel(clock_container)
        self._date_label.setObjectName("dateLabel")
        self._date_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        self._time_label = QLabel(clock_container)
        self._time_label.setObjectName("timeLabel")
        self._time_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        self._clock_layout.addWidget(self._time_label)
        self._clock_layout.addWidget(self._date_label)
        layout.addWidget(clock_container)

        self._title_bar = title_bar
        self._clock_container = clock_container
        self._update_clock()

    def _build_title_bar(self, parent: QWidget) -> QWidget:
        title_bar = _TitleBar(parent)
        title_bar.setObjectName("titleBar")

        icon_label = QLabel(title_bar)
        self._title_icon_label = icon_label

        name_label = QLabel(t("widget_clock_title"), title_bar)
        name_label.setObjectName("titleName")
        self._title_name_label = name_label
        version_label = QLabel(f"v{__version__}", title_bar)
        version_label.setObjectName("titleVersion")

        title_text_layout = QVBoxLayout()
        title_text_layout.setContentsMargins(0, 0, 0, 0)
        title_text_layout.setSpacing(0)
        title_text_layout.addWidget(name_label)
        title_text_layout.addWidget(version_label)

        settings_button = DelayedTooltipButton(title_bar)
        settings_button.setIcon(load_icon("settings"))
        settings_button.setToolTip(t("settings_tooltip"))
        settings_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        settings_button.clicked.connect(self.settings_requested.emit)
        self._settings_button = settings_button

        close_button = DelayedTooltipButton(title_bar)
        close_button.setIcon(load_icon("close"))
        close_button.setToolTip(t("close_tooltip"))
        close_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        close_button.clicked.connect(self.close)
        self._close_button = close_button

        layout = QHBoxLayout(title_bar)
        layout.addWidget(icon_label)
        layout.addLayout(title_text_layout)
        layout.addStretch(1)
        layout.addWidget(settings_button)
        layout.addWidget(close_button)
        return title_bar

    def _update_clock(self) -> None:
        now = datetime.now()
        self._date_label.setText(format_date(now))
        self._time_label.setText(format_time(now))

    def _schedule_tick(self) -> None:
        self._tick_timer.start(1000 - QTime.currentTime().msec())

    def _tick(self) -> None:
        self._update_clock()
        self._schedule_tick()

    def _refresh_accent_color(self) -> None:
        new_color = get_accent_color()
        if new_color != self._accent_color:
            self._accent_color = new_color
            self.apply_scale()

    def nativeEvent(self, event_type: bytes, message) -> tuple:
        if sys.platform == "win32" and event_type == b"windows_generic_MSG":
            msg = ctypes.cast(int(message), ctypes.POINTER(wintypes.MSG)).contents
            if msg.message == WM_DWMCOLORIZATIONCOLORCHANGED:
                self._refresh_accent_color()
        return super().nativeEvent(event_type, message)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._refresh_accent_color()
        self._update_clock()
        self._schedule_tick()
        self.visibility_changed.emit(True)

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._tick_timer.stop()
        self.visibility_changed.emit(False)

    def _restore_position(self) -> None:
        geometry = self._settings.get_overlay_geometry()
        self.move(geometry["x"], geometry["y"])

    def _save_position(self) -> None:
        self._settings.set_overlay_position(self.x(), self.y())

    def moveEvent(self, event) -> None:
        self._geometry_save_timer.start(GEOMETRY_SAVE_DELAY_MS)
        super().moveEvent(event)

    def apply_scale(self) -> None:
        scale = self._settings.get_ui_scale()
        transparent = self._settings.get_transparency_enabled()
        self._background.setStyleSheet(background_style(scale, self._accent_color, transparent))

        icon_px = round(BASE_ICON_PX * scale)
        logo_px = round(BASE_TITLE_LOGO_PX * scale)
        self._title_icon_label.setPixmap(load_icon("logo").pixmap(logo_px, logo_px))
        self._settings_button.setIconSize(QSize(icon_px, icon_px))
        self._close_button.setIconSize(QSize(icon_px, icon_px))

        tooltip_delay = self._settings.get_tooltip_delay_ms()
        self._settings_button.set_tooltip_delay_ms(tooltip_delay)
        self._close_button.set_tooltip_delay_ms(tooltip_delay)

        title_bar_layout = self._title_bar.layout()
        margin = round(12 * scale)
        spacing = round(10 * scale)
        title_bar_layout.setContentsMargins(margin, margin, margin, margin)
        title_bar_layout.setSpacing(spacing)

        clock_margin = round(16 * scale)
        self._clock_layout.setContentsMargins(clock_margin, clock_margin, clock_margin, clock_margin)
        self._clock_layout.setSpacing(round(4 * scale))
        self._clock_container.setMinimumWidth(round(BASE_MIN_WIDTH_PX * scale))

    def apply_transparency(self) -> None:
        apply_acrylic_effect(self, self._settings.get_transparency_enabled())
        self.apply_scale()

    def retranslate(self) -> None:
        self.setWindowTitle(t("widget_clock_title"))
        self._title_name_label.setText(t("widget_clock_title"))
        self._settings_button.setToolTip(t("settings_tooltip"))
        self._close_button.setToolTip(t("close_tooltip"))

    def clock_timer_active(self) -> bool:
        return self._tick_timer.isActive()
