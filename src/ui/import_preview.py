from dataclasses import make_dataclass
from functools import partial

from src.ui.song_form import details_card, part_card
from src.ui.widgets import (
    Choice,
    SegmentSetup,
    button,
    card,
    label,
    primary,
    segmented,
)
from src.ui.workbench import WorkbenchSetup, make_workbench

ImportSetup = make_dataclass(
    "ImportSetup",
    ["theme", "on_change", "on_listen", "on_cancel", "on_add", "on_choose_audio"],
    frozen=True,
    slots=True,
    kw_only=True,
)
ImportView = make_dataclass(
    "ImportView", ["workbench_view", "audio_name", "can_add"], frozen=True, slots=True
)
ImportScreen = make_dataclass(
    "ImportScreen", ["widget", "show", "refresh", "preview"], frozen=True, slots=True
)

BACKINGS = [
    Choice("midi", "MIDI tracks"),
    Choice("audio", "Audio file"),
    Choice("none", "Click only"),
]


def backing_card(import_setup, import_view):
    kind = import_view.workbench_view.details.backing_kind

    def chosen(value):
        if value == "audio":
            import_setup.on_choose_audio()
        else:
            import_setup.on_change("backing_kind", value)

    items = [
        label("Backing", role="heading"),
        segmented(SegmentSetup(BACKINGS, kind, chosen)),
    ]
    if kind == "audio" and import_view.audio_name:
        items += [
            label(import_view.audio_name, role="bold"),
            label("After adding, you line up bar 1 with the recording.", role="small"),
            button("Choose another file…", import_setup.on_choose_audio, role="link"),
        ]
    return card(*items)


def make_import_preview(import_setup):
    current = None
    add = primary("Add to catalog", import_setup.on_add)

    def left_cards(form_setup, workbench_view, thresholds_widget):
        return [
            details_card(form_setup, workbench_view.details),
            part_card(form_setup, workbench_view.source),
            backing_card(import_setup, current),
            thresholds_widget,
        ]

    workbench = make_workbench(
        WorkbenchSetup(
            theme=import_setup.theme,
            title="Import MIDI",
            actions=[button("Cancel", import_setup.on_cancel), add],
            left_cards=left_cards,
            on_change=import_setup.on_change,
            on_listen=import_setup.on_listen,
        )
    )

    def render(draw, import_view):
        nonlocal current
        current = import_view
        add.setEnabled(import_view.can_add)
        draw(import_view.workbench_view)

    return ImportScreen(
        workbench.widget,
        partial(render, workbench.show),
        partial(render, workbench.refresh),
        workbench.preview,
    )
