import time
from datetime import datetime, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from widget_clock.clock.format import format_date, format_time
from widget_clock.overlay import window as overlay_module
from widget_clock.overlay.window import OverlayWindow

from tests.conftest import windows_only


def make_overlay(qapp, settings) -> OverlayWindow:
    settings.data["overlay"]["visible_on_start"] = False
    overlay = OverlayWindow(settings)
    overlay.hide()
    return overlay


def test_timer_runs_only_while_visible(qapp, settings):
    overlay = make_overlay(qapp, settings)
    assert overlay.clock_timer_active() is False

    overlay.show()
    assert overlay.clock_timer_active() is True

    overlay.hide()
    assert overlay.clock_timer_active() is False


def test_clock_labels_updated_on_show(qapp, settings):
    overlay = make_overlay(qapp, settings)
    overlay._time_label.setText("stale")
    overlay._short_date_label.setText("stale")
    overlay._short_date_rendered_date = None

    overlay.show()
    now = datetime.now()

    assert overlay._time_label.text().rsplit(":", 1)[0] == format_time(now).rsplit(":", 1)[0]
    assert overlay._short_date_label.text() == format_date(now)
    overlay.hide()


def test_calendar_is_off_and_not_created_initially(qapp, settings):
    overlay = make_overlay(qapp, settings)

    assert overlay._calendar_toggle.isChecked() is False
    assert overlay._calendar_container is None
    assert overlay._short_date_label.text() == format_date(datetime.now())
    assert overlay._short_date_label.isHidden() is False


def test_calendar_is_only_built_and_refreshed_while_enabled(qapp, settings, monkeypatch):
    overlay = make_overlay(qapp, settings)
    calls = []
    original = overlay_module.build_month_calendar

    def tracked_build(day):
        calls.append(day)
        return original(day)

    monkeypatch.setattr(overlay_module, "build_month_calendar", tracked_build)

    overlay._update_clock()
    overlay.retranslate()
    assert calls == []

    overlay._calendar_toggle.setChecked(True)
    assert len(calls) == 1
    assert overlay._short_date_label.isHidden() is True

    overlay._update_clock()
    assert len(calls) == 1

    overlay._calendar_toggle.setChecked(False)
    overlay._update_clock()
    assert len(calls) == 1
    assert overlay._short_date_label.isHidden() is False


def test_calendar_displays_passive_month_dates_and_highlights_today(qapp, settings):
    overlay = make_overlay(qapp, settings)
    overlay._calendar_toggle.setChecked(True)
    overlay._refresh_calendar(datetime(2026, 7, 14, 12, 0, 0), force=True)

    day_labels = overlay._calendar_container.findChildren(QLabel, "calendarDay")
    today_labels = [label for label in day_labels if label.property("today")]

    assert [int(label.text()) for label in day_labels] == list(range(1, 32))
    assert [label.text() for label in today_labels] == ["14"]
    assert all(label.focusPolicy() == Qt.FocusPolicy.NoFocus for label in day_labels)
    assert all(label.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents) for label in day_labels)

    overlay._calendar_toggle.setChecked(False)
    assert overlay._calendar_container.isHidden() is True


def test_open_calendar_refreshes_once_when_date_changes(qapp, settings, monkeypatch):
    overlay = make_overlay(qapp, settings)
    calls = []
    original = overlay_module.build_month_calendar

    def tracked_build(day):
        calls.append(day)
        return original(day)

    monkeypatch.setattr(overlay_module, "build_month_calendar", tracked_build)
    overlay._calendar_toggle.setChecked(True)
    rendered_date = overlay._calendar_rendered_date
    moment = datetime(rendered_date.year, rendered_date.month, rendered_date.day)

    overlay._refresh_calendar(moment)
    assert len(calls) == 1

    overlay._refresh_calendar(moment + timedelta(days=1))
    overlay._refresh_calendar(moment + timedelta(days=1))
    assert len(calls) == 2


def test_calendar_toggle_keeps_widget_width_stable(qapp, settings):
    overlay = make_overlay(qapp, settings)
    overlay.show()
    qapp.processEvents()
    collapsed_size = overlay.size()

    overlay._calendar_toggle.setChecked(True)
    qapp.processEvents()
    expanded_size = overlay.size()

    assert expanded_size.width() == collapsed_size.width()
    assert expanded_size.height() > collapsed_size.height()

    overlay._calendar_toggle.setChecked(False)
    qapp.processEvents()
    assert overlay.size() == collapsed_size
    overlay.hide()


def test_visibility_signal_follows_show_hide(qapp, settings):
    overlay = make_overlay(qapp, settings)
    seen: list[bool] = []
    overlay.visibility_changed.connect(seen.append)

    overlay.show()
    overlay.hide()

    assert seen == [True, False]


@windows_only
def test_acrylic_warm_up_shows_window_then_hides_it(qapp, settings):
    settings.data["overlay"]["visible_on_start"] = False
    overlay = OverlayWindow(settings)

    assert overlay.isVisible() is True

    deadline = time.monotonic() + 2.0
    while overlay.isVisible() and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)

    assert overlay.isVisible() is False


def test_position_saved_after_move(qapp, settings):
    overlay = make_overlay(qapp, settings)
    overlay.move(321, 123)
    overlay._save_position()

    geometry = settings.get_overlay_geometry()
    assert geometry["x"] == 321
    assert geometry["y"] == 123
