from datetime import datetime

from widget_clock.clock.format import format_date, format_time


def test_date_format_day_month_year():
    assert format_date(datetime(2026, 7, 6, 14, 32, 5)) == "06/07/2026"


def test_time_format_hours_minutes_seconds():
    assert format_time(datetime(2026, 7, 6, 14, 32, 5)) == "14:32:05"


def test_leading_zeros():
    moment = datetime(2026, 1, 2, 3, 4, 5)
    assert format_date(moment) == "02/01/2026"
    assert format_time(moment) == "03:04:05"


def test_midnight_and_end_of_day():
    assert format_time(datetime(2026, 12, 31, 0, 0, 0)) == "00:00:00"
    assert format_time(datetime(2026, 12, 31, 23, 59, 59)) == "23:59:59"
