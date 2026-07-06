CURRENT_VERSION = 1

MIN_UI_SCALE = 0.5
MAX_UI_SCALE = 3.0

DEFAULT_HOTKEYS = [
    {"action": "toggle_overlay", "combo": "ctrl+alt+t", "enabled": True},
]

DEFAULT_SETTINGS = {
    "version": CURRENT_VERSION,
    "hotkeys": DEFAULT_HOTKEYS,
    "autostart_enabled": False,
    "overlay": {
        "x": 100,
        "y": 100,
        "visible_on_start": True,
    },
    "tooltip_delay_ms": 500,
    "ui_scale": 1.0,
    "transparency_enabled": True,
    "language": "system",
}
