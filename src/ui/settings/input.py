from dataclasses import make_dataclass
from functools import partial

from src.ui.kit_view import PictureSetup, make_kit_picture
from src.ui.plots import percent_bar
from src.ui.widgets import (
    Choice,
    SegmentSetup,
    SliderSetup,
    box,
    button,
    card,
    clear,
    column,
    combo,
    label,
    number,
    primary,
    row,
    segmented,
)

InputSetup = make_dataclass(
    "InputSetup",
    [
        "theme",
        "on_source",
        "on_device",
        "on_preset",
        "on_save_preset",
        "on_key",
        "on_learn",
        "on_unbind",
        "on_offset",
        "on_calibrate",
        "on_sound",
        "on_velocity",
        "on_next",
        "on_cancel",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
DrumRow = make_dataclass("DrumRow", ["drum", "key", "pitches"], frozen=True, slots=True)
InputView = make_dataclass(
    "InputView",
    [
        "source",
        "devices",
        "device",
        "status",
        "connected",
        "presets",
        "preset",
        "rows",
        "learning",
        "offset",
        "offset_text",
        "calibrating",
        "sound",
        "thresholds",
        "velocity_step",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
InputScreen = make_dataclass(
    "InputScreen", ["widget", "show", "hit", "frame", "progress"], frozen=True, slots=True
)

SOURCES = [
    Choice("keyboard", "Keyboard"),
    Choice("midi", "MIDI device"),
    Choice("both", "Both"),
]
SOUNDS = [Choice("module", "Kit module"), Choice("app", "This app")]


def field_row(title, *items):
    name = label(title, role="dim")
    name.setFixedWidth(100)
    return row(name, *items, None, spacing=10)


def source_card(input_setup, input_view):
    devices = [Choice(None, "First connected"), *(Choice(d, d) for d in input_view.devices)]
    if input_view.device and input_view.device not in input_view.devices:
        devices.append(Choice(input_view.device, f"{input_view.device} (not connected)"))
    presets = [Choice(name, name) for name in input_view.presets]
    color = input_setup.theme.on_time if input_view.connected else input_setup.theme.dim
    status = label(f'<span style="color:{color}">●</span> {input_view.status}')
    return card(
        field_row(
            "Play with",
            segmented(SegmentSetup(SOURCES, input_view.source, input_setup.on_source)),
        ),
        field_row(
            "MIDI device",
            combo(SegmentSetup(devices, input_view.device, input_setup.on_device)),
            status,
        ),
        field_row(
            "Kit preset",
            combo(SegmentSetup(presets, input_view.preset, input_setup.on_preset)),
            button("Save as preset…", input_setup.on_save_preset, role="link"),
        ),
    )


def drum_table(input_setup, input_view, meters):
    heading = [label(t, role="caption") for t in ["DRUM", "KEYBOARD", "MIDI NOTES"]]
    heading[0].setFixedWidth(120)
    heading[1].setFixedWidth(90)
    lines = [row(*heading, None, label("LAST HIT", role="caption"), 80)]
    for drum_row in input_view.rows:
        learning = input_view.learning == drum_row.drum.name
        name = label(drum_row.drum.label, role="bold")
        name.setFixedWidth(120)
        key = button(
            drum_row.key or "—", partial(input_setup.on_key, drum_row.drum.name), role="pad"
        )
        key.setFixedWidth(90)
        if learning:
            notes = [label("Hit the pad or key now…", role="badge")]
        else:
            notes = [
                button(
                    f"{pitch}  ✕",
                    partial(input_setup.on_unbind, pitch),
                    role="chip",
                    tip="Remove this note",
                )
                for pitch in drum_row.pitches
            ]
        bar = percent_bar(input_setup.theme, 0, input_setup.theme.accent)
        bar.setFixedWidth(110)
        value = label("", role="small")
        value.setFixedWidth(26)
        meters[drum_row.drum.name] = bar, value
        action = button(
            "Cancel" if learning else "Learn",
            input_setup.on_cancel
            if learning
            else partial(input_setup.on_learn, drum_row.drum.name),
            role="link",
        )
        action.setObjectName("link")
        action.setAccessibleName(f"learn {drum_row.drum.name}")
        action.setFixedWidth(64)
        lines.append(row(name, key, *notes, None, bar, value, action, spacing=6))
    return card(*lines, spacing=5)


def calibration_card(input_setup, input_view, progress):
    milliseconds = round(input_view.offset * 1000)
    typed = number(
        SliderSetup(-500, 500, milliseconds, lambda ms: input_setup.on_offset(ms / 1000))
    )
    typed.setSuffix(" ms")
    items = [
        label("Timing calibration", role="heading"),
        label("Play along to the clicks so scoring matches what you hear.", role="small"),
    ]
    if input_view.calibrating:
        progress.setText("Play on every click…")
        items += [
            progress,
            row(button("Cancel", input_setup.on_cancel), None),
        ]
    else:
        items += [
            row(typed, None, primary("Calibrate…", input_setup.on_calibrate)),
            label(input_view.offset_text, role="small", wrap=True),
        ]
    return card(*items)


def velocity_card(input_setup, input_view):
    thresholds = input_view.thresholds
    items = [
        label("Where my drums sound", role="heading"),
        segmented(SegmentSetup(SOUNDS, input_view.sound, input_setup.on_sound)),
        label(
            "Kit module: the app stays silent for your own hits. Remembered per device.",
            role="small",
            wrap=True,
        ),
        label("Dynamics", role="bold"),
        label(
            f"ghost up to {thresholds.ghost_max} · accent from {thresholds.accent_min}",
            role="dim",
        ),
    ]
    step = input_view.velocity_step
    if step:
        items += [
            label(f"Play a few {step} hits, then press Next.", role="badge"),
            row(
                primary("Next", input_setup.on_next),
                button("Cancel", input_setup.on_cancel),
                None,
            ),
        ]
    else:
        items.append(row(button("Calibrate…", input_setup.on_velocity), None))
    return card(*items)


def make_input(input_setup):
    picture = make_kit_picture(PictureSetup(input_setup.theme, input_setup.on_learn))
    layout = column()
    widget = box(layout)
    meters = {}
    progress = label(role="badge")

    def show(input_view):
        nonlocal progress
        clear(layout)
        meters.clear()
        progress = label(role="badge")
        left = column(
            source_card(input_setup, input_view),
            drum_table(input_setup, input_view, meters),
            None,
            spacing=12,
        )
        picture.widget.setParent(None)
        right = column(
            card(
                label("Your kit", role="heading"),
                label("Hit a pad to see it light up. Click one to remap it.", role="small"),
                picture.widget,
            ),
            calibration_card(input_setup, input_view, progress),
            velocity_card(input_setup, input_view),
            None,
            spacing=12,
        )
        side = box(right)
        side.setFixedWidth(360)
        columns = row(box(left), side, spacing=18)
        columns.setStretch(0, 1)
        layout.addLayout(columns)

    def hit(drum, velocity):
        picture.hit(drum)
        if drum in meters:
            bar, value = meters[drum]
            bar.set_score(velocity / 127 * 100)
            value.setText(str(velocity))

    return InputScreen(widget, show, hit, picture.frame, lambda text: progress.setText(text))
