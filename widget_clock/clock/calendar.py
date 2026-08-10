import calendar
from dataclasses import dataclass
from datetime import date

from widget_clock.i18n import t

MONTH_KEYS = (
    "month_january",
    "month_february",
    "month_march",
    "month_april",
    "month_may",
    "month_june",
    "month_july",
    "month_august",
    "month_september",
    "month_october",
    "month_november",
    "month_december",
)

WEEKDAY_KEYS = (
    "weekday_monday_short",
    "weekday_tuesday_short",
    "weekday_wednesday_short",
    "weekday_thursday_short",
    "weekday_friday_short",
    "weekday_saturday_short",
    "weekday_sunday_short",
)


@dataclass(frozen=True)
class MonthCalendar:
    title: str
    weekday_labels: tuple[str, ...]
    weeks: tuple[tuple[int | None, ...], ...]


def build_month_calendar(day: date) -> MonthCalendar:
    weeks = tuple(
        tuple(value or None for value in week)
        for week in calendar.Calendar(firstweekday=calendar.MONDAY).monthdayscalendar(day.year, day.month)
    )
    return MonthCalendar(
        title=f"{t(MONTH_KEYS[day.month - 1])} {day.year}",
        weekday_labels=tuple(t(key) for key in WEEKDAY_KEYS),
        weeks=weeks,
    )
