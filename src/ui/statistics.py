from dataclasses import make_dataclass
from functools import partial

from src.ui.plots import (
    ColumnData,
    LineData,
    MonthData,
    column_plot,
    line_plot,
    month_plot,
    percent_bar,
)
from src.ui.scale import fixed_width
from src.ui.theme import color_of_score
from src.ui.widgets import (
    Screen,
    box,
    button,
    card,
    clear,
    column,
    label,
    row,
    scroll,
)

StatisticsSetup = make_dataclass(
    "StatisticsSetup",
    ["theme", "header", "on_month", "on_loop"],
    frozen=True,
    slots=True,
)
StatisticsView = make_dataclass(
    "StatisticsView",
    [
        "minutes",
        "minute_labels",
        "total_text",
        "month_name",
        "month_days",
        "trend",
        "trend_labels",
        "weak_drums",
        "weak_songs",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
WeakRow = make_dataclass(
    "WeakRow", ["name", "score", "action", "song_id", "loop"], frozen=True, slots=True
)


def weak_line(statistics_setup, weak_row):
    theme = statistics_setup.theme
    name = label(weak_row.name)
    fixed_width(name, 190)
    value = label(f"{weak_row.score:.0f}%", role="dim")
    fixed_width(value, 40)
    color = color_of_score(theme, weak_row.score)
    items = [name, percent_bar(theme, weak_row.score, color), value]
    if weak_row.action:
        on_click = partial(statistics_setup.on_loop, weak_row)
        items.append(button(weak_row.action, on_click, role="link"))
    return row(*items)


def make_statistics(statistics_setup):
    theme = statistics_setup.theme
    layout = column(spacing=12, margins=18)
    body = scroll(box(layout))
    widget = box(column(statistics_setup.header.widget, body, spacing=0))

    def weak_card(title, weak_rows, empty):
        lines = [weak_line(statistics_setup, weak_row) for weak_row in weak_rows]
        return card(
            label(title, role="caption"),
            *(lines or [label(empty, role="small")]),
            None,
        )

    def show(statistics_view):
        clear(layout)
        minutes = card(
            row(
                label("MINUTES PER DAY · LAST 30 DAYS", role="caption"),
                None,
                label(statistics_view.total_text, role="small"),
            ),
            column_plot(
                ColumnData(theme, statistics_view.minutes, statistics_view.minute_labels, "min")
            ),
        )
        calendar = card(
            row(
                label("PRACTICE CALENDAR", role="caption"),
                None,
                button("◀", partial(statistics_setup.on_month, -1), tip="Previous month"),
                label(statistics_view.month_name, role="bold"),
                button("▶", partial(statistics_setup.on_month, 1), tip="Next month"),
            ),
            month_plot(MonthData(theme, statistics_view.month_days)),
        )
        line_data = LineData(theme, statistics_view.trend, 0, 100, statistics_view.trend_labels)
        accuracy = card(
            label("ACCURACY · WHOLE RUNS BY DAY", role="caption"),
            line_plot(line_data, height=200),
            None,
        )
        top = row(calendar, accuracy, spacing=12)
        top.setStretch(0, 1)
        top.setStretch(1, 1)
        bottom = row(
            weak_card(
                "DRUMS YOU MISS MOST",
                statistics_view.weak_drums,
                "No weak drum in your recent runs.",
            ),
            weak_card(
                "SONGS TO WORK ON",
                statistics_view.weak_songs,
                "No weak song in your recent runs.",
            ),
            spacing=12,
        )
        bottom.setStretch(0, 1)
        bottom.setStretch(1, 1)
        layout.addWidget(minutes)
        layout.addLayout(top)
        layout.addLayout(bottom)
        layout.addStretch()

    return Screen(widget, show)
