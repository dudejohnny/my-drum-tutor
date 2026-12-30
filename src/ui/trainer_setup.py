from dataclasses import make_dataclass, replace

from src.ui.plots import StairData, stairs
from src.ui.scale import fixed_width
from src.ui.widgets import (
    Choice,
    Screen,
    SegmentSetup,
    SliderSetup,
    box,
    button,
    card,
    clear,
    column,
    label,
    number,
    primary,
    row,
    segmented,
    slider,
)

TrainerForm = make_dataclass(
    "TrainerForm",
    ["use_loop", "start_bpm", "end_bpm", "step", "step_unit", "success_score", "needed"],
    frozen=True,
    slots=True,
)
TrainerView = make_dataclass(
    "TrainerView",
    ["form", "loop", "song_bpm", "bpm_limits", "tempos"],
    frozen=True,
    slots=True,
)
TrainerUi = make_dataclass(
    "TrainerUi",
    ["theme", "header", "on_change", "on_start", "on_cancel"],
    frozen=True,
    slots=True,
)

UNITS = [Choice("bpm", "BPM"), Choice("percent", "%")]
NEEDED = [Choice(1, "1"), Choice(2, "2"), Choice(3, "3")]


def tempo_field(trainer_ui, trainer_view, name, title):
    low, high = trainer_view.bpm_limits.low, trainer_view.bpm_limits.high
    value = round(getattr(trainer_view.form, name))
    spin = number(
        SliderSetup(
            low,
            high,
            value,
            lambda bpm: trainer_ui.on_change(replace(trainer_view.form, **{name: bpm})),
        )
    )
    percent = label(f"BPM · {value / trainer_view.song_bpm:.0%}", role="small")
    return column(label(title, role="dim"), spin, percent, spacing=4)


def make_trainer_setup(trainer_ui):
    theme = trainer_ui.theme
    layout = column(spacing=12, margins=28)
    panel = box(layout, role="card")
    fixed_width(panel, 920)
    body = column(row(None, panel, None), None, margins=30)
    widget = box(column(trainer_ui.header.widget, body, spacing=0))

    def show(trainer_view):
        form = trainer_view.form
        clear(layout)

        def change(**values):
            trainer_ui.on_change(replace(form, **values))

        parts = [Choice(False, "Whole song")]
        loop = trainer_view.loop
        if loop:
            parts.insert(0, Choice(True, f"Loop: bars {loop.first + 1}–{loop.last + 1}"))
        step = number(SliderSetup(1, 50, round(form.step), lambda v: change(step=v)))
        success = slider(
            SliderSetup(60, 100, form.success_score, lambda v: change(success_score=v))
        )
        controls = column(
            label("Practise", role="dim"),
            segmented(SegmentSetup(parts, form.use_loop, lambda v: change(use_loop=v))),
            row(
                tempo_field(trainer_ui, trainer_view, "start_bpm", "Start tempo"),
                tempo_field(trainer_ui, trainer_view, "end_bpm", "End tempo"),
            ),
            label("Step up by", role="dim"),
            row(
                step,
                segmented(SegmentSetup(UNITS, form.step_unit, lambda v: change(step_unit=v))),
                None,
            ),
            label("A pass counts as a success at", role="dim"),
            row(success, label(f"{form.success_score}%", role="value")),
            label("Successes needed at each tempo", role="dim"),
            row(
                segmented(SegmentSetup(NEEDED, form.needed, lambda v: change(needed=v))),
                label("in a row"),
                None,
            ),
            label(
                "A failed pass resets the count. The tempo never steps back down.",
                role="small",
            ),
            None,
            spacing=8,
        )
        tempos = trainer_view.tempos
        climb = card(
            row(
                label("YOUR CLIMB", role="caption"),
                None,
                label(
                    f"{len(tempos)} steps · at least {len(tempos) * form.needed} passes",
                    role="small",
                ),
            ),
            stairs(StairData(theme, tempos)),
        )
        preview = card(
            label("While you play, the screen shows:", role="small"),
            row(
                label(f"{tempos[0]:.0f} BPM", role="value"),
                label(f"step 1 of {len(tempos)} · {'○' * form.needed}", role="dim"),
                None,
            ),
        )
        layout.addWidget(label("Speed trainer", role="title"))
        layout.addWidget(
            label("Start slow. The tempo steps up each time you prove you own it.", role="dim")
        )
        columns = row(controls, column(climb, preview, None), spacing=40)
        columns.setStretch(0, 1)
        columns.setStretch(1, 1)
        layout.addLayout(columns)
        layout.addLayout(
            row(
                None,
                button("Cancel", trainer_ui.on_cancel),
                primary("Start trainer", trainer_ui.on_start),
            )
        )

    return Screen(widget, show)
