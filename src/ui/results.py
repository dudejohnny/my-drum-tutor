from dataclasses import make_dataclass

from src.chart.drums import DRUM_BY_NAME
from src.ui.plots import (
    BarGridData,
    HistogramData,
    LineData,
    bar_grid,
    histogram,
    line_plot,
    percent_bar,
)
from src.ui.scale import fixed_width
from src.ui.summary import counts_bar, counts_legend, timing_text
from src.ui.theme import color_of_score
from src.ui.widgets import (
    Screen,
    box,
    button,
    card,
    column,
    label,
    row,
    scroll,
    stars,
)

ResultsSetup = make_dataclass(
    "ResultsSetup",
    ["theme", "header", "on_bar", "on_suggestion", "on_export"],
    frozen=True,
    slots=True,
)
ResultsView = make_dataclass(
    "ResultsView",
    [
        "run_record",
        "new_best",
        "previous_best",
        "drum_scores",
        "bar_scores",
        "bar_count",
        "weak_name",
        "histogram",
        "windows",
        "trend",
        "trend_labels",
        "suggestions",
    ],
    frozen=True,
    slots=True,
)


def score_card(results_setup, results_view):
    theme = results_setup.theme
    run = results_view.run_record
    summary = run.summary
    badge = []
    if results_view.new_best:
        badge = [row(label("New best at this tempo", role="badge"), None)]
    previous = "No earlier whole run at this tempo."
    if results_view.previous_best is not None:
        previous = f"Previous best at {run.bpm:.0f} BPM: {results_view.previous_best:.0f}%"
    milliseconds = round(summary.mean_offset * 1000)
    timing = "on the beat"
    if milliseconds:
        timing = f"{milliseconds:+} ms {'late' if milliseconds > 0 else 'early'}"
    return card(
        label("SCORE", role="caption"),
        row(label(f"{summary.score:.0f}%", role="huge"), stars(summary.stars, theme, size=34)),
        *badge,
        row(
            column(
                label("Longest streak", role="small"),
                label(f"{summary.best_streak} notes", role="value"),
            ),
            column(label("Average timing", role="small"), label(timing, role="value")),
            None,
            spacing=30,
        ),
        label(previous, role="small"),
        None,
    )


def hits_card(results_setup, results_view):
    theme = results_setup.theme
    summary = results_view.run_record.summary
    windows = results_view.windows
    return card(
        label("HITS", role="caption"),
        counts_bar(theme, summary.counts),
        counts_legend(theme, summary.counts),
        label("TIMING SPREAD", role="caption"),
        histogram(HistogramData(theme, results_view.histogram, windows.on_time, windows.late)),
        label(timing_text(summary), role="small"),
        None,
    )


def drum_row(theme, drum_score):
    name = label(DRUM_BY_NAME[drum_score.drum].label)
    fixed_width(name, 90)
    value = label(f"{drum_score.score:.0f}%", role="dim")
    fixed_width(value, 40)
    color = color_of_score(theme, drum_score.score)
    return row(name, percent_bar(theme, drum_score.score, color), value)


def drums_card(results_setup, results_view):
    ordered = sorted(results_view.drum_scores, key=lambda d: -d.score)
    return card(
        label("BY DRUM", role="caption"),
        *(drum_row(results_setup.theme, drum_score) for drum_score in ordered),
        None,
        spacing=10,
    )


def bars_card(results_setup, results_view):
    theme = results_setup.theme
    grid = bar_grid(
        BarGridData(
            theme, results_view.bar_scores, results_view.bar_count, results_setup.on_bar
        )
    )
    legend = "".join(
        f'<span style="color:{color}">■</span> {name}&nbsp;&nbsp;&nbsp;&nbsp;'
        for color, name in [
            (theme.on_time, "on time"),
            (theme.late, "mostly early or late"),
            (theme.missed, "many missed"),
        ]
    )
    weak = results_view.weak_name
    return card(
        row(
            label("BAR BY BAR", role="caption"),
            None,
            label("click a bar to loop it", role="small"),
        ),
        grid,
        label(legend + (f"Weakest: {weak}" if weak else ""), role="small"),
        None,
    )


def trend_card(results_setup, results_view):
    plot = line_plot(
        LineData(results_setup.theme, results_view.trend, 0, 100, results_view.trend_labels),
        height=190,
    )
    return card(
        label("YOUR LAST 10 RUNS", role="caption"),
        plot,
        label("Score %, whole runs at this strictness", role="small"),
        None,
    )


def next_card(results_setup, results_view):
    cards = []
    for i, suggestion in enumerate(results_view.suggestions):
        key = "Enter" if i == 0 else ""
        cards.append(
            button(
                f"{suggestion.title}\n{suggestion.detail}" + (f"\n{key}" if key else ""),
                lambda suggestion=suggestion: results_setup.on_suggestion(suggestion),
                role="nextmain" if i == 0 else "next",
            )
        )
    cards.append(
        button(
            "Save my playing\nExport this run as a MIDI file",
            results_setup.on_export,
            role="next",
        )
    )
    return card(label("WHAT NEXT", role="caption"), row(*cards, spacing=14))


def make_results(results_setup):
    layout = column(spacing=12, margins=18)
    body = box(layout)
    widget = box(column(results_setup.header.widget, scroll(body), spacing=0))

    def show(results_view):
        top = row(
            score_card(results_setup, results_view),
            hits_card(results_setup, results_view),
            drums_card(results_setup, results_view),
            spacing=12,
        )
        top.setStretch(0, 4)
        top.setStretch(1, 5)
        top.setStretch(2, 5)
        middle = row(
            bars_card(results_setup, results_view),
            trend_card(results_setup, results_view),
            spacing=12,
        )
        middle.setStretch(0, 2)
        middle.setStretch(1, 1)
        layout.addLayout(top)
        layout.addLayout(middle)
        layout.addWidget(next_card(results_setup, results_view))
        layout.addStretch()

    return Screen(widget, show)
