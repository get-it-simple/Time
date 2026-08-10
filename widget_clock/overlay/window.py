import ctypes
import sys
from ctypes import wintypes
from datetime import date, datetime

from PySide6.QtCore import QSize, Qt, QTime, QTimer, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout, QVBoxLayout, QWidget

from widget_clock import __version__
from widget_clock.clock.calendar import build_month_calendar
from widget_clock.clock.format import format_date, format_time
from widget_clock.i18n import t
from widget_clock.overlay.icons import DelayedTooltipButton, DelayedTooltipCheckBox, load_icon, toggle_switch_style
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
BASE_TIME_FONT_PX = 36
BASE_SHORT_DATE_FONT_PX = 18
BASE_CALENDAR_TITLE_FONT_PX = 15
BASE_CALENDAR_FONT_PX = 12
BASE_CALENDAR_CELL_WIDTH_PX = 30
BASE_CALENDAR_CELL_HEIGHT_PX = 26
BASE_MIN_WIDTH_PX = 266


def background_style(scale: float, accent_color: str, transparent: bool = True) -> str:
    font_px = round(BASE_FONT_PX * scale)
    title_font_px = round(BASE_TITLE_FONT_PX * scale)
    version_font_px = round(BASE_VERSION_FONT_PX * scale)
    time_font_px = round(BASE_TIME_FONT_PX * scale)
    short_date_font_px = round(BASE_SHORT_DATE_FONT_PX * scale)
    calendar_title_font_px = round(BASE_CALENDAR_TITLE_FONT_PX * scale)
    calendar_font_px = round(BASE_CALENDAR_FONT_PX * scale)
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
#background #timeLabel {{
    font-size: {time_font_px}px;
    font-weight: 600;
    color: #f2f2f5;
}}
#background #shortDateLabel {{
    background: rgba(255, 255, 255, 12);
    border: 1px solid transparent;
    border-radius: {control_radius}px;
    padding: {round(5 * scale)}px {round(10 * scale)}px;
    font-size: {short_date_font_px}px;
    color: #f2f2f5;
}}
#background #calendarTitle {{
    font-size: {calendar_title_font_px}px;
    font-weight: 600;
    color: #f2f2f5;
}}
#background #calendarWeekday {{
    font-size: {calendar_font_px}px;
    color: #9a9a9a;
}}
#background #calendarDay {{
    background: rgba(255, 255, 255, 12);
    border: 1px solid transparent;
    border-radius: {control_radius}px;
    font-size: {calendar_font_px}px;
    color: #f2f2f5;
}}
#background #calendarDay[today="true"] {{
    background: rgba(255, 255, 255, 28);
    border: 1px solid {accent_color};
    font-weight: 600;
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

        self._time_label = QLabel(clock_container)
        self._time_label.setObjectName("timeLabel")
        self._time_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        self._short_date_label = QLabel(clock_container)
        self._short_date_label.setObjectName("shortDateLabel")
        self._short_date_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._short_date_label.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._short_date_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._clock_layout.addWidget(self._time_label)
        self._clock_layout.addWidget(self._short_date_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(clock_container)

        self._title_bar = title_bar
        self._clock_container = clock_container
        self._calendar_container = None
        self._calendar_title_label = None
        self._calendar_grid = None
        self._calendar_cells: list[QLabel] = []
        self._calendar_rendered_date: date | None = None
        self._short_date_rendered_date: date | None = None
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

        calendar_toggle = DelayedTooltipCheckBox(title_bar)
        calendar_toggle.setObjectName("calendarToggle")
        calendar_toggle.setToolTip(t("calendar_toggle_tooltip"))
        calendar_toggle.setAccessibleName(t("calendar_toggle_tooltip"))
        calendar_toggle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        calendar_toggle.setChecked(False)
        calendar_toggle.toggled.connect(self._set_calendar_visible)
        self._calendar_toggle = calendar_toggle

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
        layout.addWidget(calendar_toggle)
        layout.addWidget(settings_button)
        layout.addWidget(close_button)
        return title_bar

    def _update_clock(self) -> None:
        now = datetime.now()
        self._time_label.setText(format_time(now))
        if self._calendar_toggle.isChecked():
            self._refresh_calendar(now)
        else:
            self._refresh_short_date(now)

    def _refresh_short_date(self, moment: datetime, force: bool = False) -> None:
        current_date = moment.date()
        if not force and current_date == self._short_date_rendered_date:
            return
        self._short_date_label.setText(format_date(moment))
        self._short_date_rendered_date = current_date

    def _set_calendar_visible(self, enabled: bool) -> None:
        self.setUpdatesEnabled(False)
        try:
            if enabled:
                self._ensure_calendar()
                self._short_date_label.hide()
                self._refresh_calendar(datetime.now(), force=True)
                self._calendar_container.show()
            else:
                if self._calendar_container is not None:
                    self._calendar_container.hide()
                    self._calendar_rendered_date = None
                self._refresh_short_date(datetime.now(), force=True)
                self._short_date_label.show()
            self.layout().activate()
            self.adjustSize()
        finally:
            self.setUpdatesEnabled(True)
            self.update()

    def _ensure_calendar(self) -> None:
        if self._calendar_container is not None:
            return

        container = QWidget(self._clock_container)
        container.setObjectName("calendarContainer")
        container.hide()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        title_label = QLabel(container)
        title_label.setObjectName("calendarTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        title_label.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(title_label)

        grid_container = QWidget(container)
        grid = QGridLayout(grid_container)
        grid.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(grid_container)

        self._calendar_container = container
        self._calendar_title_label = title_label
        self._calendar_grid = grid
        self._clock_layout.addWidget(container)

    def _refresh_calendar(self, moment: datetime, force: bool = False) -> None:
        if not self._calendar_toggle.isChecked():
            return

        current_date = moment.date()
        if not force and current_date == self._calendar_rendered_date:
            return

        model = build_month_calendar(current_date)
        self._calendar_title_label.setText(model.title)
        self._clear_calendar_grid()

        for column, weekday in enumerate(model.weekday_labels):
            label = self._calendar_label(weekday, "calendarWeekday")
            self._calendar_grid.addWidget(label, 0, column)

        for row, week in enumerate(model.weeks, start=1):
            for column, day_number in enumerate(week):
                if day_number is None:
                    label = self._calendar_label("", "calendarEmpty")
                else:
                    label = self._calendar_label(str(day_number), "calendarDay")
                    label.setProperty("today", day_number == current_date.day)
                self._calendar_grid.addWidget(label, row, column)

        self._calendar_rendered_date = current_date
        self._apply_calendar_scale()

    def _calendar_label(self, text: str, object_name: str) -> QLabel:
        label = QLabel(text, self._calendar_container)
        label.setObjectName(object_name)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._calendar_cells.append(label)
        return label

    def _clear_calendar_grid(self) -> None:
        self._calendar_cells.clear()
        while self._calendar_grid.count():
            item = self._calendar_grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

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
        self._calendar_toggle.setStyleSheet(toggle_switch_style("calendarToggle", scale))

        tooltip_delay = self._settings.get_tooltip_delay_ms()
        self._calendar_toggle.set_tooltip_delay_ms(tooltip_delay)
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
        if self._calendar_toggle.isChecked():
            self._apply_calendar_scale()

    def _apply_calendar_scale(self) -> None:
        if self._calendar_container is None:
            return
        scale = self._settings.get_ui_scale()
        self._calendar_container.layout().setSpacing(round(8 * scale))
        self._calendar_grid.setHorizontalSpacing(round(4 * scale))
        self._calendar_grid.setVerticalSpacing(round(4 * scale))
        cell_width = round(BASE_CALENDAR_CELL_WIDTH_PX * scale)
        cell_height = round(BASE_CALENDAR_CELL_HEIGHT_PX * scale)
        for label in self._calendar_cells:
            label.setFixedSize(cell_width, cell_height)

    def apply_transparency(self) -> None:
        apply_acrylic_effect(self, self._settings.get_transparency_enabled())
        self.apply_scale()

    def retranslate(self) -> None:
        self.setWindowTitle(t("widget_clock_title"))
        self._title_name_label.setText(t("widget_clock_title"))
        self._calendar_toggle.setToolTip(t("calendar_toggle_tooltip"))
        self._calendar_toggle.setAccessibleName(t("calendar_toggle_tooltip"))
        self._settings_button.setToolTip(t("settings_tooltip"))
        self._close_button.setToolTip(t("close_tooltip"))
        if self._calendar_toggle.isChecked():
            self._refresh_calendar(datetime.now(), force=True)

    def clock_timer_active(self) -> bool:
        return self._tick_timer.isActive()
