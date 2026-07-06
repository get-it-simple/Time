import pytest

from widget_clock.hotkeys.binding import MOD_ALT, MOD_CONTROL, MOD_SHIFT, combo_to_hotkey, normalize_combo, parse_combo


def test_default_combo_maps_to_registerhotkey_arguments():
    modifiers, vk = combo_to_hotkey("ctrl+alt+t")

    assert modifiers == MOD_CONTROL | MOD_ALT
    assert vk == 0x54


def test_normalize_lowercases_and_strips():
    assert normalize_combo("Ctrl + Alt + T") == "ctrl+alt+t"


def test_parse_rejects_unknown_key():
    with pytest.raises(ValueError):
        parse_combo("ctrl+alt+bogus")


def test_combo_requires_non_modifier_key():
    with pytest.raises(ValueError):
        combo_to_hotkey("ctrl+alt")


def test_combo_rejects_two_plain_keys():
    with pytest.raises(ValueError):
        combo_to_hotkey("ctrl+a+b")


def test_shift_and_numpad():
    modifiers, vk = combo_to_hotkey("shift+num5")

    assert modifiers == MOD_SHIFT
    assert vk == 0x65
