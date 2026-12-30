from dataclasses import make_dataclass
from functools import partial

from src.chart.drums import DRUM_BY_NAME
from src.ui.free_grid import make_free_grid
from src.ui.meter import make_meter
from src.ui.plots import HistogramData, histogram, percent_bar
from src.ui.scale import fixed_width
from src.ui.theme import color_of_score
from src.ui.widgets import (
    Choice,
    SegmentSetup,
    SliderSetup,
    ToggleSetup,
    box,
    button,
    card,
    clear,
    column,
    label,
    offset_text,
    row,
    segmented,
    slider,
    toggle,
)

FreeSetupUi = make_dataclass(
    "FreeSetupUi",
    ["theme", "header", "on_play", "on_tempo", "on_meter", "on_grid", "on_metronome"],
    frozen=True,
    slots=True,
)
ControlsView = make_dataclass(
    "ControlsView",
    ["playing", "bpm", "bpm_limits", "meter", "grid", "meters", "grids", "metronome_on"],
    frozen=True,
    slots=True,
)
SessionView = make_dataclass(
    "SessionView",
    [
        "grid_data",
        "share",
        "hit_count",
        "mean_offset",
        "spread",
        "seconds",
        "histogram",
        "windows",
        "drum_scores",
        "last_text",
        "meter",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
FreeView = make_dataclass("FreeView", ["controls", "session"], frozen=True, slots=True)
FreeScreen = make_dataclass("FreeScreen", ["widget", "show", "update"], frozen=True, slots=True)


def controls_card(free_setup_ui, controls_view):
    theme = free_setup_ui.theme
    idle = not controls_view.playing
    play = button("■" if controls_view.playing else "▶", free_setup_ui.on_play, role="round")
    low, high = controls_view.bpm_limits.low, controls_view.bpm_limits.high
    tempo = slider(SliderSetup(low, high, controls_view.bpm, free_setup_ui.on_tempo))
    tempo.setTracking(False)
    less = button("−", partial(free_setup_ui.on_tempo, controls_view.bpm - 1), role="pad")
    more = button("+", partial(free_setup_ui.on_tempo, controls_view.bpm + 1), role="pad")
    meters = [Choice(meter, meter) for meter in controls_view.meters]
    grids = [Choice(name, name.title()) for name in controls_view.grids]
    meter_row = segmented(SegmentSetup(meters, controls_view.meter, free_setup_ui.on_meter))
    grid_row = segmented(SegmentSetup(grids, controls_view.grid, free_setup_ui.on_grid))
    metronome = toggle(
        ToggleSetup(theme, controls_view.metronome_on, free_setup_ui.on_metronome)
    )
    for widget in [less, more, tempo, meter_row, grid_row]:
        widget.setEnabled(idle)
    one_note = controls_view.grid.removesuffix("s")
    return card(
        row(
            column(play, label("Space", role="small"), None),
            column(
                label("TEMPO", role="caption"),
                row(less, label(f"{controls_view.bpm}", role="big"), label("BPM"), more),
                tempo,
                None,
            ),
            column(
                label("TIME SIGNATURE", role="caption"),
                meter_row,
                label("METRONOME", role="caption"),
                row(metronome, label("accent on beat 1", role="small"), None),
                None,
            ),
            column(
                label("GRADE AGAINST", role="caption"),
                grid_row,
                label(f"Every hit is matched to the nearest {one_note} note.", role="small"),
                label("The session is saved to your history.", role="small"),
                None,
            ),
            spacing=40,
        )
    )


def make_free_play(free_setup_ui):
    theme = free_setup_ui.theme
    grid = make_free_grid(theme)
    share = label("—", role="big")
    hits = label("", role="small")
    facts = label("", role="bold")
    histogram_slot = column()
    last = label("—", role="value")
    meter = make_meter(theme)
    drum_rows = column(spacing=6)
    controls_slot = column()
    session = card(
        label("THIS SESSION", role="caption"),
        row(share, column(label("on time"), hits, spacing=0), None),
        facts,
        histogram_slot,
    )
    side = column(
        session,
        card(
            label("LAST HIT", role="caption"),
            last,
            meter.widget,
            label("BY DRUM", role="caption"),
            drum_rows,
            None,
        ),
        spacing=10,
    )
    side_box = box(side)
    fixed_width(side_box, 364)
    grid_card = column(
        row(
            label("YOUR HITS ON THE GRID", role="caption"),
            None,
            label("left of a line is early, right is late", role="small"),
        ),
        grid.widget,
        margins=16,
    )
    grid_card.setStretch(1, 1)
    top = row(
        box(grid_card, role="card"),
        side_box,
        spacing=12,
    )
    top.setStretch(0, 1)
    body = column(top, controls_slot, spacing=12, margins=14)
    body.setStretch(0, 1)
    widget = box(column(free_setup_ui.header.widget, body, spacing=0))
    drawn = None

    def show_controls(controls_view):
        clear(controls_slot)
        controls_slot.addWidget(controls_card(free_setup_ui, controls_view))

    def update(session_view):
        nonlocal drawn
        grid.show(session_view.grid_data)
        meter.show(session_view.meter)
        last.setText(session_view.last_text)
        last.setStyleSheet(f"color: {session_view.meter.color};")
        count = session_view.hit_count
        share.setText(f"{session_view.share:.0%}" if count else "—")
        share.setStyleSheet(f"color: {color_of_score(theme, session_view.share * 100)};")
        hits.setText(f"of {count} hits")
        minutes, rest = divmod(int(session_view.seconds), 60)
        facts.setText(
            f"Average {offset_text(session_view.mean_offset)}   ·   "
            f"Spread ±{session_view.spread * 1000:.0f} ms   ·   {minutes}:{rest:02}"
        )
        if (count, session_view.windows) == drawn:
            return
        drawn = count, session_view.windows
        clear(histogram_slot)
        windows = session_view.windows
        histogram_slot.addWidget(
            histogram(
                HistogramData(theme, session_view.histogram, windows.on_time, windows.late)
            )
        )
        clear(drum_rows)
        for score in session_view.drum_scores:
            name = label(DRUM_BY_NAME[score.drum].label)
            fixed_width(name, 84)
            offset = label(f"{score.mean_offset * 1000:+.0f} ms", role="small")
            bar = percent_bar(theme, score.score, color_of_score(theme, score.score))
            drum_rows.addLayout(
                row(name, bar, label(f"{score.score:.0f}%", role="dim"), offset)
            )

    def show(free_view):
        nonlocal drawn
        drawn = None
        show_controls(free_view.controls)
        update(free_view.session)

    return FreeScreen(widget, show, update)
