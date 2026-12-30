from dataclasses import make_dataclass
from functools import partial

from src.ui.settings.rows import field_row
from src.ui.widgets import (
    Choice,
    Screen,
    SegmentSetup,
    SliderSetup,
    ToggleSetup,
    box,
    button,
    card,
    clear,
    column,
    label,
    segmented,
    slider,
    toggle,
)

DisplaySetup = make_dataclass(
    "DisplaySetup",
    ["theme", "on_preference", "on_size", "on_full_screen"],
    frozen=True,
    slots=True,
)

THEMES = [Choice("dark", "Dark"), Choice("light", "Light"), Choice("system", "Follow system")]
STYLES = [Choice("full", "Full notation"), Choice("heads", "Heads only")]
BARS = [Choice(n, str(n)) for n in range(1, 9)]
WindowSize = make_dataclass("WindowSize", ["width", "height"], frozen=True, slots=True)
SIZES = [WindowSize(1280, 800), WindowSize(1440, 900), WindowSize(1920, 1080)]


def scale_row(display_setup, title, name, value, *, low, high):
    shown = label(f"{value}%", role="bold")

    def moved(percent):
        shown.setText(f"{percent}%")
        if not control.isSliderDown():
            display_setup.on_preference(name, percent)

    def released():
        display_setup.on_preference(name, control.value())

    control = slider(SliderSetup(low, high, value, moved))
    control.setObjectName(name)
    control.setFixedWidth(320)
    control.sliderReleased.connect(released)
    return field_row(title, control, shown)


def make_display(display_setup):
    layout = column(spacing=12)
    widget = box(layout)

    def segment(title, name, choices, value):
        change = partial(display_setup.on_preference, name)
        return field_row(title, segmented(SegmentSetup(choices, value, change)))

    def show(preferences):
        clear(layout)
        sizes = [
            button(f"{size.width} × {size.height}", partial(display_setup.on_size, size))
            for size in SIZES
        ]
        sizes.append(button("Full screen", display_setup.on_full_screen))
        sticking = toggle(
            ToggleSetup(
                display_setup.theme,
                preferences.show_sticking,
                partial(display_setup.on_preference, "show_sticking"),
            )
        )
        cards = [
            card(
                label("Window", role="heading"),
                segment("Theme", "theme", THEMES, preferences.theme),
                field_row("Window size", *sizes),
                scale_row(
                    display_setup,
                    "Interface scale",
                    "interface_scale",
                    preferences.interface_scale,
                    low=75,
                    high=200,
                ),
            ),
            card(
                label("Chart", role="heading"),
                segment("Notation", "notation_style", STYLES, preferences.notation_style),
                segment("Bars per line", "bars_per_line", BARS, preferences.bars_per_line),
                scale_row(
                    display_setup,
                    "Notation scale",
                    "notation_scale",
                    preferences.notation_scale,
                    low=50,
                    high=250,
                ),
                field_row("Sticking marks", sticking),
            ),
        ]
        for item in cards:
            layout.addWidget(item)
        layout.addStretch()

    return Screen(widget, show)
