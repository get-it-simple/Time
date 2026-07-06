import time
from datetime import datetime

from widget_clock.clock.format import format_date, format_time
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
    overlay._date_label.setText("stale")
    overlay._time_label.setText("stale")

    overlay.show()
    now = datetime.now()

    assert overlay._date_label.text() == format_date(now)
    assert overlay._time_label.text().rsplit(":", 1)[0] == format_time(now).rsplit(":", 1)[0]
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
