from dataclasses import astuple, fields, make_dataclass

from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainter

from src.ui.painter import rounded
from src.ui.plots import plot_widget
from src.ui.widgets import (
    box,
    button,
    clear,
    column,
    keys_text,
    label,
    primary,
    row,
    stars,
)

SummarySetup = make_dataclass(
    "SummarySetup",
    ["theme", "on_retry", "on_results", "on_loop", "on_export"],
    frozen=True,
    slots=True,
)
SummaryView = make_dataclass(
    "SummaryView",
    [
        "heading",
        "summary",
        "new_best",
        "bpm",
        "note",
        "weakest_bar",
        "has_results",
    ],
    frozen=True,
    slots=True,
)
SummaryBar = make_dataclass("SummaryBar", ["widget", "show", "hide"], frozen=True, slots=True)

STATES = [
    ("on_time", "On time", "on_time"),
    ("early", "Early", "early"),
    ("late", "Late", "late"),
    ("soft", "Too soft", "early"),
    ("loud", "Too loud", "late"),
    ("missed", "Missed", "missed"),
    ("extra", "Extra", "missed"),
]


def counts_bar(theme, counts):
    def draw(painter, widget):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        total = sum(getattr(counts, field.name) for field in fields(counts))
        left = 0.0
        for name, _, color in STATES:
            share = getattr(counts, name) / total if total else 0
            width = share * (widget.width() - 12)
            if width:
                rect = QRectF(left, 2, max(3.0, width), 12)
                rounded(painter, rect, color=getattr(theme, color), radius=3)
                left += max(3.0, width) + 2

    return plot_widget(16, draw)


def counts_legend(theme, counts):
    return row(
        *(
            column(
                label(
                    f'<span style="color:{getattr(theme, color)}">●</span> {title}',
                    role="small",
                ),
                label(str(getattr(counts, name)), role="value"),
                spacing=2,
            )
            for name, title, color in STATES
        ),
        spacing=14,
    )


def timing_text(summary):
    milliseconds = round(summary.mean_offset * 1000)
    if not milliseconds:
        return "Average timing on the beat"
    side = "late" if milliseconds > 0 else "early"
    return f"Average timing {milliseconds:+} ms {side}"


def make_summary_bar(summary_setup):
    theme = summary_setup.theme
    layout = row(spacing=24, margins=16)
    widget = box(layout, role="card")
    widget.hide()

    def show(summary_view):
        clear(layout)
        summary = summary_view.summary
        played = any(astuple(summary.counts))
        left = column(
            label(summary_view.heading, role="caption"),
            row(
                label(f"{summary.score:.0f}%" if played else "—", role="big"),
                stars(summary.stars, theme, size=28),
                None,
            ),
            spacing=4,
        )
        if summary_view.new_best:
            left.addLayout(
                row(label(f"New best at {summary_view.bpm:.0f} BPM", role="badge"), None)
            )
        elif summary_view.note:
            left.addWidget(label(summary_view.note, role="small"))
        detail = [
            timing_text(summary),
            f"Longest streak {summary.best_streak} notes",
        ]
        if summary_view.weakest_bar is not None:
            detail.append(f"Weakest: bar {summary_view.weakest_bar + 1}")
        middle = column(
            label("HITS", role="caption"),
            counts_bar(theme, summary.counts),
            counts_legend(theme, summary.counts),
            label(" · ".join(detail), role="small"),
            spacing=8,
        )
        results = primary("Full results  ⏎", summary_setup.on_results)
        results.setEnabled(summary_view.has_results)
        weakest = summary_view.weakest_bar
        loop = button(
            "Loop weakest bar" if weakest is None else f"Loop bar {weakest + 1}",
            lambda: summary_setup.on_loop(weakest),
        )
        loop.setEnabled(weakest is not None)
        actions = column(
            row(button(keys_text("Retry  (Ctrl+R)"), summary_setup.on_retry), results),
            row(loop, button("Save my playing (MIDI)", summary_setup.on_export)),
        )
        layout.addLayout(left)
        layout.addLayout(middle, 1)
        layout.addLayout(actions)
        widget.show()

    return SummaryBar(widget, show, widget.hide)
