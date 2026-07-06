import json

from widget_clock.settings.schema import CURRENT_VERSION, DEFAULT_SETTINGS
from widget_clock.settings.store import SettingsStore


def test_defaults_created_on_first_load(tmp_path):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    data = store.load()

    assert path.exists()
    assert data == DEFAULT_SETTINGS
    assert data["version"] == CURRENT_VERSION
    assert data["hotkeys"][0] == {"action": "toggle_overlay", "combo": "ctrl+alt+t", "enabled": True}


def test_values_persist_between_loads(tmp_path):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    store.load()
    store.set_overlay_position(250, 300)
    store.set_hotkey("toggle_overlay", "ctrl+shift+f9", True)
    store.set_transparency_enabled(False)
    store.flush()

    reloaded = SettingsStore(path)
    data = reloaded.load()

    assert data["overlay"]["x"] == 250
    assert data["overlay"]["y"] == 300
    assert data["hotkeys"][0]["combo"] == "ctrl+shift+f9"
    assert data["transparency_enabled"] is False


def test_unknown_keys_are_preserved_via_merge(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"version": CURRENT_VERSION, "custom": 42}), encoding="utf-8")

    store = SettingsStore(path)
    data = store.load()

    assert data["custom"] == 42
    assert data["hotkeys"] == DEFAULT_SETTINGS["hotkeys"]


def test_corrupt_file_falls_back_to_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")

    store = SettingsStore(path)
    data = store.load()

    assert data == DEFAULT_SETTINGS
    assert path.with_suffix(".json.bak").exists()


def test_ui_scale_clamped_on_load(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"version": CURRENT_VERSION, "ui_scale": 99}), encoding="utf-8")

    store = SettingsStore(path)
    data = store.load()

    assert data["ui_scale"] == 3.0


def test_newer_version_loaded_without_changes(tmp_path):
    path = tmp_path / "settings.json"
    payload = dict(DEFAULT_SETTINGS)
    payload["version"] = CURRENT_VERSION + 5
    path.write_text(json.dumps(payload), encoding="utf-8")

    store = SettingsStore(path)
    data = store.load()

    assert data["version"] == CURRENT_VERSION + 5


def test_unknown_hotkey_action_rejected(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    store.load()

    try:
        store.set_hotkey("does_not_exist", "ctrl+alt+t")
        raised = False
    except ValueError:
        raised = True

    assert raised
