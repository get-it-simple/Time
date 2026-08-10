from datetime import date

import widget_clock.i18n as i18n
from widget_clock.clock.calendar import build_month_calendar


def _calendar_days(year: int, month: int) -> list[int]:
    model = build_month_calendar(date(year, month, 1))
    return [day for week in model.weeks for day in week if day is not None]


def test_calendar_contains_every_day_of_leap_year_february():
    i18n.setup("en")
    model = build_month_calendar(date(2024, 2, 1))

    assert model.weeks[0] == (None, None, None, 1, 2, 3, 4)
    assert _calendar_days(2024, 2) == list(range(1, 30))


def test_calendar_supports_four_and_six_week_months():
    i18n.setup("en")

    assert len(build_month_calendar(date(2021, 2, 1)).weeks) == 4
    assert len(build_month_calendar(date(2026, 3, 1)).weeks) == 6
    assert _calendar_days(2026, 3) == list(range(1, 32))


def test_calendar_uses_localized_month_and_weekday_labels():
    i18n.setup("en")
    english = build_month_calendar(date(2026, 7, 1))
    i18n.setup("uk")
    ukrainian = build_month_calendar(date(2026, 7, 1))

    assert english.title == "July 2026"
    assert english.weekday_labels == ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    assert ukrainian.title == "Липень 2026"
    assert ukrainian.weekday_labels == ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд")
