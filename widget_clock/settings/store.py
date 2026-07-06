import copy
import json
import logging
import os
from pathlib import Path
from typing import Callable, Optional

from widget_clock.settings.migrations import migrate
from widget_clock.settings.schema import DEFAULT_SETTINGS, MAX_UI_SCALE, MIN_UI_SCALE

logger = logging.getLogger(__name__)


class SettingsStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.data = copy.deepcopy(DEFAULT_SETTINGS)
        self._save_scheduler: Optional[Callable[[], None]] = None
        self._dirty = False

    def set_save_scheduler(self, scheduler: Optional[Callable[[], None]]) -> None:
        self._save_scheduler = scheduler

    def _request_save(self) -> None:
        if self._save_scheduler is None:
            self.save()
            return
        self._dirty = True
        self._save_scheduler()

    def flush(self) -> None:
        if self._dirty:
            self.save()

    def load(self) -> dict:
        if not self.path.exists():
            self.data = copy.deepcopy(DEFAULT_SETTINGS)
            self.save()
            return self.data

        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            logger.warning("Failed to read settings file %s, falling back to defaults", self.path)
            self._backup_corrupt_file()
            self.data = copy.deepcopy(DEFAULT_SETTINGS)
            self.save()
            return self.data

        data = migrate(data)
        self.data = _merge_defaults(data, DEFAULT_SETTINGS)
        self._clamp()
        return self.data

    def _backup_corrupt_file(self) -> None:
        try:
            backup_path = self.path.with_suffix(self.path.suffix + ".bak")
            self.path.replace(backup_path)
        except OSError:
            pass

    def save(self) -> None:
        tmp_path = self.path.with_suffix(self.path.suffix + ".tmp")
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
        os.replace(tmp_path, self.path)
        self._dirty = False

    def _clamp(self) -> None:
        self.data["ui_scale"] = max(MIN_UI_SCALE, min(MAX_UI_SCALE, self.data["ui_scale"]))

    def get_hotkeys(self) -> list[dict]:
        return self.data["hotkeys"]

    def set_hotkey(self, action: str, combo: str, enabled: bool = True) -> None:
        for hotkey in self.data["hotkeys"]:
            if hotkey["action"] == action:
                hotkey["combo"] = combo
                hotkey["enabled"] = enabled
                self.save()
                return
        raise ValueError(f"Unknown hotkey action: {action}")

    def get_autostart_enabled(self) -> bool:
        return self.data["autostart_enabled"]

    def set_autostart_enabled(self, enabled: bool) -> None:
        self.data["autostart_enabled"] = bool(enabled)
        self.save()

    def get_tooltip_delay_ms(self) -> int:
        return self.data["tooltip_delay_ms"]

    def set_tooltip_delay_ms(self, ms: int) -> None:
        self.data["tooltip_delay_ms"] = int(ms)
        self.save()

    def get_overlay_geometry(self) -> dict:
        return self.data["overlay"]

    def set_overlay_position(self, x: int, y: int) -> None:
        self.data["overlay"].update({"x": x, "y": y})
        self._request_save()

    def get_ui_scale(self) -> float:
        return self.data["ui_scale"]

    def set_ui_scale(self, scale: float) -> None:
        self.data["ui_scale"] = max(MIN_UI_SCALE, min(MAX_UI_SCALE, scale))
        self.save()

    def get_transparency_enabled(self) -> bool:
        return self.data["transparency_enabled"]

    def set_transparency_enabled(self, enabled: bool) -> None:
        self.data["transparency_enabled"] = bool(enabled)
        self.save()

    def get_language(self) -> str:
        return self.data["language"]

    def set_language(self, language: str) -> None:
        self.data["language"] = language
        self.save()


def _merge_defaults(data: dict, defaults: dict) -> dict:
    result = copy.deepcopy(defaults)
    _deep_update(result, data)
    return result


def _deep_update(base: dict, overrides: dict) -> None:
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_update(base[key], value)
        else:
            base[key] = value
