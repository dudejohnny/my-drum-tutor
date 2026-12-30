from dataclasses import make_dataclass, replace
from functools import partial

from src.chart.model import Section
from src.ui.song_form import details_card, part_card
from src.ui.widgets import (
    SliderSetup,
    button,
    card,
    label,
    line_edit,
    number,
    primary,
    row,
)
from src.ui.workbench import WorkbenchSetup, make_workbench

EditorSetup = make_dataclass(
    "EditorSetup",
    ["theme", "on_change", "on_listen", "on_done", "on_audio", "on_align", "on_export"]
    + ["on_remove"],
    frozen=True,
    slots=True,
)
EditorScreen = make_dataclass(
    "EditorScreen", ["widget", "show", "refresh", "preview"], frozen=True, slots=True
)
EditorView = make_dataclass(
    "EditorView", ["workbench_view", "audio_name"], frozen=True, slots=True
)


def sections_card(form_setup, sections, *, bar_count):
    current = list(sections)

    def edit(index, name, value):
        current[index] = replace(current[index], **{name: value})
        form_setup.on_change("sections", list(current))

    def add():
        last = min(current[-1].last_bar + 1, bar_count - 1) if current else 0
        form_setup.on_change("sections", [*current, Section("New section", last, last)])

    def delete(index):
        form_setup.on_change("sections", [s for i, s in enumerate(current) if i != index])

    def bar_field(index, name, value):
        field = number(
            SliderSetup(1, bar_count, value + 1, lambda bar: edit(index, name, bar - 1))
        )
        field.setObjectName(name)
        return field

    rows = []
    for i, section in enumerate(current):
        rows.append(
            row(
                line_edit(section.name, partial(edit, i, "name"), placeholder="Name"),
                bar_field(i, "first_bar", section.first_bar),
                label("to", role="small"),
                bar_field(i, "last_bar", section.last_bar),
                button("✕", partial(delete, i), role="link", tip="Delete section"),
                spacing=4,
            )
        )
    return card(
        label("Sections", role="heading"),
        *rows,
        row(button("Add section", add), None),
    )


def make_song_editor(editor_setup):
    current = None

    def audio_card():
        items = [label("Audio", role="heading")]
        if current.audio_name:
            items += [
                label(current.audio_name, role="bold"),
                row(
                    button("Align…", editor_setup.on_align),
                    button("Replace…", editor_setup.on_audio),
                    None,
                ),
            ]
        else:
            items += [row(button("Attach audio…", editor_setup.on_audio), None)]
        return card(*items)

    def file_card():
        return card(
            label("Song file", role="heading"),
            row(
                button("Export song…", editor_setup.on_export),
                button("Remove…", editor_setup.on_remove),
                None,
            ),
        )

    def left_cards(form_setup, workbench_view, thresholds_widget):
        details = workbench_view.details
        return [
            details_card(form_setup, details, with_tags=True),
            sections_card(form_setup, details.recipe.sections, bar_count=details.bar_count),
            part_card(form_setup, workbench_view.source),
            thresholds_widget,
            audio_card(),
            file_card(),
        ]

    workbench = make_workbench(
        WorkbenchSetup(
            theme=editor_setup.theme,
            title="Edit song",
            actions=[primary("Done", editor_setup.on_done)],
            left_cards=left_cards,
            on_change=editor_setup.on_change,
            on_listen=editor_setup.on_listen,
        )
    )

    def render(draw, editor_view):
        nonlocal current
        current = editor_view
        draw(editor_view.workbench_view)

    return EditorScreen(
        workbench.widget,
        partial(render, workbench.show),
        partial(render, workbench.refresh),
        workbench.preview,
    )
