from widget_clock import app as app_module
from widget_clock.app import WidgetClockApp
from widget_clock.settings_window.window import SettingsWindow


class _FakeDialog:
    class DialogCode:
        Accepted = 1

    next_transparency = None

    def __init__(self, settings, *args, **kwargs) -> None:
        self._settings = settings

    def exec(self) -> int:
        if self.next_transparency is not None:
            self._settings.set_transparency_enabled(self.next_transparency)
        return self.DialogCode.Accepted


class _FakeHotkeys:
    def __init__(self) -> None:
        self.started = False
        self.stopped = False

    def stop(self) -> None:
        self.stopped = True

    def start(self) -> None:
        self.started = True

    def reload(self) -> None:
        pass


class _FakeOverlay:
    def __init__(self) -> None:
        self.transparency_applies = 0
        self.scale_applies = 0
        self.warm_ups = 0
        self.retranslated = False

    def apply_transparency(self) -> None:
        self.transparency_applies += 1

    def apply_scale(self) -> None:
        self.scale_applies += 1

    def retranslate(self) -> None:
        self.retranslated = True


class _FakeTray:
    def __init__(self) -> None:
        self.retranslated = False
        self.autostart_enabled = None

    def retranslate(self) -> None:
        self.retranslated = True

    def set_autostart_enabled(self, enabled: bool) -> None:
        self.autostart_enabled = enabled


class _FakeSettings:
    def __init__(self, transparency_enabled: bool) -> None:
        self.transparency_enabled = transparency_enabled

    def get_language(self) -> str:
        return "en"

    def get_autostart_enabled(self) -> bool:
        return False

    def get_transparency_enabled(self) -> bool:
        return self.transparency_enabled

    def set_transparency_enabled(self, enabled: bool) -> None:
        self.transparency_enabled = enabled


def _make_clock_app(settings: _FakeSettings) -> WidgetClockApp:
    clock_app = WidgetClockApp.__new__(WidgetClockApp)
    clock_app.hotkeys = _FakeHotkeys()
    clock_app.settings = settings
    clock_app.autostart = object()
    clock_app.overlay = _FakeOverlay()
    clock_app.tray = _FakeTray()
    return clock_app


def _run_settings_flow(monkeypatch, initial_transparency: bool, next_transparency: bool | None) -> WidgetClockApp:
    _FakeDialog.next_transparency = next_transparency
    monkeypatch.setattr(app_module, "SettingsWindow", _FakeDialog)
    monkeypatch.setattr(app_module.i18n, "setup", lambda language: None)

    clock_app = _make_clock_app(_FakeSettings(initial_transparency))
    clock_app._open_settings()
    return clock_app


def test_open_settings_does_not_reapply_overlay_transparency_when_setting_is_unchanged(monkeypatch):
    clock_app = _run_settings_flow(monkeypatch, True, None)

    assert clock_app.overlay.transparency_applies == 0
    assert clock_app.overlay.scale_applies == 1
    assert clock_app.overlay.warm_ups == 0
    assert clock_app.overlay.retranslated is True


def test_settings_window_accept_does_not_apply_overlay_transparency(qapp, settings):
    class Overlay:
        def __init__(self) -> None:
            self.transparency_applies = 0

        def apply_transparency(self) -> None:
            self.transparency_applies += 1

    overlay = Overlay()
    dialog = SettingsWindow(settings, overlay=overlay)
    dialog.accept()

    assert overlay.transparency_applies == 0