from dataclasses import make_dataclass
from functools import partial

from src.ui.scale import fixed_width
from src.ui.widgets import (
    Choice,
    Screen,
    SegmentSetup,
    box,
    button,
    card,
    clear,
    column,
    combo,
    label,
    row,
    scroll,
    segmented,
)

HistorySetup = make_dataclass(
    "HistorySetup",
    ["header", "on_song", "on_period", "on_open", "on_delete", "on_clear"],
    frozen=True,
    slots=True,
)
HistoryRow = make_dataclass(
    "HistoryRow",
    ["run_id", "when", "title", "tempo", "part", "strictness", "device", "score", "stars"],
    frozen=True,
    slots=True,
    kw_only=True,
)
HistoryView = make_dataclass(
    "HistoryView",
    ["rows", "songs", "song", "period", "can_clear"],
    frozen=True,
    slots=True,
)

PERIODS = [
    Choice(0, "All time"),
    Choice(1, "Today"),
    Choice(7, "7 days"),
    Choice(30, "30 days"),
]
COLUMNS = [150, 0, 90, 130, 90, 170, 120]
HEADINGS = ["When", "Song", "Tempo", "Range", "Strictness", "Input", "Result"]
SHOWN = 200


def cells(texts, *, role=""):
    labels = []
    for text, width in zip(texts, COLUMNS, strict=True):
        cell = label(text, role=role)
        if width:
            fixed_width(cell, width)
        labels.append(cell)
    return labels


def history_line(history_setup, history_row):
    stars = "★" * history_row.stars
    result = f"{history_row.score} {stars}"
    items = cells(
        [
            history_row.when,
            history_row.title,
            history_row.tempo,
            history_row.part,
            history_row.strictness,
            history_row.device,
            result,
        ]
    )
    buttons = box(row(spacing=6))
    if history_row.run_id is not None:
        buttons.layout().addWidget(
            button("Results", partial(history_setup.on_open, history_row.run_id), role="link")
        )
        buttons.layout().addWidget(
            button("Delete", partial(history_setup.on_delete, history_row.run_id), role="link")
        )
    fixed_width(buttons, 130)
    line = row(*items, buttons, spacing=10)
    line.setStretch(1, 1)
    return line


def make_history(history_setup):
    filters = column()
    rows = column(spacing=6)
    body = column(
        filters,
        card(
            row(*cells(HEADINGS, role="caption"), 130, spacing=10),
            scroll(box(rows)),
        ),
        spacing=12,
        margins=18,
    )
    body.setStretch(1, 1)
    header = history_setup.header
    widget = box(column(header.widget, body, spacing=0))

    def show(history_view):
        clear(filters)
        songs = [Choice(None, "All songs"), *history_view.songs]
        clearing = []
        if history_view.can_clear:
            clearing = [button("Clear this song's history…", history_setup.on_clear)]
        filters.addLayout(
            row(
                combo(SegmentSetup(songs, history_view.song, history_setup.on_song)),
                segmented(SegmentSetup(PERIODS, history_view.period, history_setup.on_period)),
                None,
                *clearing,
                spacing=14,
            )
        )
        clear(rows)
        for history_row in history_view.rows[:SHOWN]:
            rows.addLayout(history_line(history_setup, history_row))
        if not history_view.rows:
            rows.addWidget(label("No runs yet. Play a song to the end.", role="small"))
        if len(history_view.rows) > SHOWN:
            rows.addWidget(
                label(f"Showing the newest {SHOWN}. Narrow the filter.", role="small")
            )
        rows.addStretch()

    return Screen(widget, show)
