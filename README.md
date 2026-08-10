# Time (widget)

A minimal always-on-top clock widget for Windows. Shows the current time in a
small translucent overlay, with an optional current-month calendar that can
be expanded from the title bar. The overlay can be toggled from anywhere with
a global hotkey or the system tray.

![Time overlay demo](assets/2026-08-11_002902.jpg)

![Time overlay demo](assets/2026-08-11_002912.jpg)

<details>
<summary>Run, Build, Test details</summary>

## Running from source

```
pip install -r requirements.txt
python -m widget_clock
```

## Building a standalone executable

```
python build.py
```

`build.py` checks that all packages in `requirements.txt` are installed at
the required versions. If anything is missing or outdated, it lists the
packages and asks whether to install them with `pip` before continuing. It
then runs PyInstaller and produces `dist/WidgetClock.exe`.

`settings.json` is created next to the executable the first time it runs.

## Running the tests

```
python -m pytest
```

Tests run in parallel via `pytest-xdist` (configured in `pytest.ini`). Tests
that need real Windows APIs are skipped on non-Windows platforms.

</details>

<details>
<summary>Features</summary>

- Always-on-top, frameless widget that stays visible over fullscreen and
  borderless games without stealing input focus or injecting into other
  processes.
- Windows 11 acrylic transparency/blur effect with rounded corners and a
  1px border in the current Windows accent color. The transparency can be
  turned off in Settings for a solid background.
- Centered time with seconds (`HH:mm:ss`) and a passive, button-styled short
  date (`DD/MM/YYYY`) below it. A compact title-bar switch replaces the short
  date with a localized Monday-first calendar of the current month.
- The calendar switch starts off after every app launch, keeps the widget
  width stable between states, and highlights the current day. All displayed
  dates remain passive and do not accept clicks or keyboard focus.
- Zero background work: the clock timer runs only while the widget is
  visible. While hidden, the app performs no updates, polling, or other
  operations - it only waits for the hotkey and tray events.
- Configurable global hotkey (default `Ctrl+Alt+T` toggles the widget),
  captured from a shortcut input, then registered via the native Windows
  `RegisterHotKey` API for compatibility with key-remapping tools. The
  hotkey is paused while Settings is open so editing a shortcut cannot
  trigger it.
- System tray icon with Show/Hide Clock, Settings, Start with Windows, and
  Exit; left-click on the tray icon toggles the widget.
- Optional autostart on Windows login via the `HKCU\...\Run` registry key
  (no administrator rights required), toggled in Settings or the tray menu.
- Drag the title bar to move the widget; the position is restored on the
  next launch.
- The interface scale in Settings is a slider that applies to the widget
  immediately as it's dragged.
- English and Ukrainian interface languages, following the Windows locale
  by default.
      </details>

<details>
<summary>Extra details</summary>

## Settings file (`settings.json`)

The settings file is plain JSON, stored next to the application (or next to
`WidgetClock.exe` for the packaged build), and is safe to edit by hand while
the app is not running. If the format changes in a future version, the file
is migrated automatically on load.

| Field                  | Type            | Description                                                                                              |
| ---------------------- | --------------- | -------------------------------------------------------------------------------------------------------- |
| `version`              | integer         | Settings schema version, used for migrations.                                                            |
| `hotkeys`              | array           | Global hotkey bindings. Each entry is `{ "action": string, "combo": string, "enabled": bool }`.          |
| `autostart_enabled`    | bool            | Whether the app starts automatically on Windows login.                                                   |
| `overlay`              | object          | Widget window state: `{ "x", "y" }` (pixels) and `"visible_on_start"` (bool).                            |
| `tooltip_delay_ms`     | integer         | Delay, in milliseconds, before action button tooltips appear.                                            |
| `ui_scale`             | float (0.5-3.0) | Widget interface scale factor (fonts, icons). 1.0 is 100%.                                               |
| `transparency_enabled` | bool            | Whether the widget background uses the translucent acrylic effect. If disabled, the background is solid. |
| `language`             | string          | UI language code (`"en"`, `"uk"`) or `"system"` to follow the Windows locale. Defaults to `"system"`.    |

The current-month calendar switch is session-only and is intentionally not
stored in `settings.json`; it is off after every application launch.

### Hotkey actions

| Action           | Default combo | Effect                      |
| ---------------- | ------------- | --------------------------- |
| `toggle_overlay` | `ctrl+alt+t`  | Show/hide the clock widget. |

Hotkey combos are stored as `+`-separated key names, e.g. `ctrl+alt+t`,
`ctrl+shift+f9`, `win+s`. Modifier keys: `ctrl`, `alt`, `shift`, `win`.
Numpad digit keys are written as `num0`-`num9`.

## Known limitations

- True exclusive-fullscreen games (not borderless or "fullscreen windowed")
  can render above the widget; use borderless/windowed fullscreen mode for
  the widget to remain visible.
- The acrylic blur effect requires Windows 11 22H2 or later; on older Windows
  versions the widget falls back to a plain semi-transparent background.
- On startup, the widget briefly flashes near its last position, hides,
  and then re-appears if "visible on start" is enabled. This warm-up
  cycle is required for the acrylic blur to render correctly; without it
  the first show of the window has a solid background.
- Global hotkeys are subject to Windows UIPI: an elevated foreground
  application will not receive hotkeys from a non-elevated Widget Clock, and
  vice versa.
- The widget position is stored in raw pixel coordinates. If a monitor is
  disconnected or resolution changes, the widget may appear off-screen and
  need to be dragged back manually.
- If `WidgetClock.exe` is moved after enabling autostart, the registry entry
  still points at the old path; re-enable autostart from Settings to update
  it.

</details>

## Supported languages

| Language               | Code | Added by |
| ---------------------- | ---- | -------- |
| English                | `en` | author   |
| Українська (Ukrainian) | `uk` | author   |

<details>
<summary>How to add a new translation</summary>

1. **Create the language file.** Copy `widget_clock/i18n/en.py` to a new file named after the
   [ISO 639-1](https://en.wikipedia.org/wiki/List_of_ISO_639-1_codes) code of the language
   (e.g. `widget_clock/i18n/de.py` for German). Translate every string value; do not change
   the keys.

2. **Register the language in the i18n module.** Open `widget_clock/i18n/__init__.py` and make
   two additions:
    - Add the code to `AVAILABLE_LANGUAGES`:
        ```python
        AVAILABLE_LANGUAGES: list[str] = ["en", "uk", "de"]
        ```
    - Add a branch in `_load_language_strings()` to import the new module:
        ```python
        def _load_language_strings(language: str) -> dict[str, str]:
            if language == "uk":
                from widget_clock.i18n.uk import STRINGS
                return STRINGS
            if language == "de":
                from widget_clock.i18n.de import STRINGS
                return STRINGS
            return {}
        ```

3. **Add tests.** In `tests/test_i18n.py`, add a test that calls `i18n.setup("de")` and
   asserts at least one translated string is returned correctly.

4. **Update this table** in `README.md` with the new language and your name.

5. **Bump the version** in `widget_clock/__init__.py` (required for every source change).

</details>

<details>
<summary>Third-party packages</summary>

| Package                                                | License                           | Notes           |
| ------------------------------------------------------ | --------------------------------- | --------------- |
| [PySide6](https://pypi.org/project/PySide6/)           | LGPL-3.0                          |                 |
| [PyInstaller](https://pyinstaller.org/)                | GPL-2.0 with Bootloader Exception | build tool only |
| [pytest](https://pytest.org/)                          | MIT                               | test only       |
| [pytest-xdist](https://pypi.org/project/pytest-xdist/) | MIT                               | test only       |

</details>
