from dataclasses import make_dataclass
from functools import partial

from src.ui.scale import fixed_width
from src.ui.settings.rows import field_row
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
    combo,
    label,
    segmented,
    slider,
)

AudioSetup = make_dataclass(
    "AudioSetup",
    ["on_output", "on_test", "on_volume", "on_kit", "on_click"],
    frozen=True,
    slots=True,
)
AudioView = make_dataclass(
    "AudioView",
    ["outputs", "output", "volumes", "kits", "kit", "clicks", "click"],
    frozen=True,
    slots=True,
)
Volume = make_dataclass("Volume", ["name", "title", "percent"], frozen=True, slots=True)


def volume_row(audio_setup, volume):
    value = label(f"{volume.percent}%", role="bold")

    def moved(percent):
        value.setText(f"{percent}%")
        audio_setup.on_volume(volume.name, percent)

    control = slider(SliderSetup(0, 100, volume.percent, moved))
    control.setObjectName(volume.name)
    fixed_width(control, 320)
    return field_row(volume.title, control, value)


def make_audio(audio_setup):
    layout = column(spacing=12)
    widget = box(layout)

    def show(audio_view):
        clear(layout)
        outputs = [Choice(None, "System default")]
        outputs += [Choice(name, name) for name in audio_view.outputs]
        if audio_view.output and audio_view.output not in audio_view.outputs:
            outputs.append(Choice(audio_view.output, f"{audio_view.output} (not connected)"))
        kits = [Choice(name, name.title()) for name in audio_view.kits]
        clicks = [Choice(name, name.title()) for name in audio_view.clicks]
        cards = [
            card(
                label("Output", role="heading"),
                field_row(
                    "Audio output",
                    combo(SegmentSetup(outputs, audio_view.output, audio_setup.on_output)),
                    button("Test", audio_setup.on_test),
                ),
            ),
            card(
                label("Volumes", role="heading"),
                *map(partial(volume_row, audio_setup), audio_view.volumes),
            ),
            card(
                label("Sounds", role="heading"),
                field_row(
                    "Drum kit",
                    segmented(SegmentSetup(kits, audio_view.kit, audio_setup.on_kit)),
                ),
                field_row(
                    "Metronome",
                    segmented(SegmentSetup(clicks, audio_view.click, audio_setup.on_click)),
                ),
            ),
        ]
        for item in cards:
            layout.addWidget(item)
        layout.addStretch()

    return Screen(widget, show)
