from calendar import Calendar
from dataclasses import make_dataclass
from datetime import timedelta

CalendarInput = make_dataclass(
    "CalendarInput", ["year", "month", "practice_days"], frozen=True, slots=True
)
CalendarDay = make_dataclass(
    "CalendarDay", ["date", "seconds", "in_month"], frozen=True, slots=True
)
SeriesInput = make_dataclass(
    "SeriesInput", ["today", "count", "practice_days"], frozen=True, slots=True
)


def seconds_by_day(practice_days):
    return {day.day: day.seconds for day in practice_days}


def month_days(calendar_input):
    seconds = seconds_by_day(calendar_input.practice_days)
    dates = Calendar().itermonthdates(calendar_input.year, calendar_input.month)
    return [
        CalendarDay(
            date, seconds.get(date.isoformat(), 0.0), date.month == calendar_input.month
        )
        for date in dates
    ]


def day_series(series_input):
    seconds = seconds_by_day(series_input.practice_days)
    first = series_input.today - timedelta(days=series_input.count - 1)
    dates = (first + timedelta(days=i) for i in range(series_input.count))
    return [CalendarDay(date, seconds.get(date.isoformat(), 0.0), True) for date in dates]
