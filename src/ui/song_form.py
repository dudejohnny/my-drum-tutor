from dataclasses import make_dataclass
from functools import partial

from src.chart.drums import DRUM_BY_NAME, DRUMS
from src.ui.widgets import (
    Choice,
    SegmentSetup,
    SliderSetup,
    ToggleSetup,
    card,
    clock_text,
    column,
    combo,
    label,
    line_edit,
    row,
    segmented,
    slider,
    toggle,
)

FormSetup = make_dataclass("FormSetup", ["theme", "on_change"], frozen=True, slots=True)
ThresholdsCard = make_dataclass(
    "ThresholdsCard", ["widget", "show_counts"], frozen=True, slots=True
)

PitchPick = make_dataclass("PitchPick", ["pitch", "drum"], frozen=True, slots=True)

LEVELS_OF_DIFFICULTY = [Choice(n, str(n)) for n in range(1, 5)]


def fact(title, value):
    return column(label(title, role="small"), label(value, role="bold"), spacing=2)


def details_card(form_setup, song_details, *, with_tags=False):
    change = form_setup.on_change
    title = line_edit(song_details.title, partial(change, "title"), placeholder="Title")
    artist = line_edit(
        song_details.artist, partial(change, "artist"), placeholder="Artist or collection"
    )
    difficulty = segmented(
        SegmentSetup(
            LEVELS_OF_DIFFICULTY, song_details.difficulty, partial(change, "difficulty")
        )
    )
    tags = []
    if with_tags:

        def tagged(text):
            change("tags", [tag.strip() for tag in text.split(",") if tag.strip()])

        tags = [
            label("Tags, separated by commas", role="small"),
            line_edit(", ".join(song_details.tags), tagged),
        ]
    return card(
        label("Song details", role="heading"),
        label("Title", role="small"),
        title,
        label("Artist or collection", role="small"),
        artist,
        label("Difficulty", role="small"),
        difficulty,
        *tags,
        row(
            fact("Tempo", f"{song_details.bpm:.0f} BPM"),
            fact("Time", song_details.meter),
            fact("Bars", str(song_details.bar_count)),
            fact("Length", clock_text(song_details.seconds)),
            spacing=16,
        ),
    )


def part_label(part):
    name = f" · track “{part.name}”" if part.name else f" · track {part.track + 1}"
    return f"Channel {part.channel + 1}{name} · {part.note_count} notes"


def part_card(form_setup, source):
    choices = [Choice(part, part_label(part)) for part in source.parts]
    if source.part is None:
        choices.insert(0, Choice(None, "Choose the drum part…"))
    picker = combo(SegmentSetup(choices, source.part, partial(form_setup.on_change, "part")))
    hint = "Found automatically. Pick another if this is wrong."
    if source.part is None:
        hint = "This file has no obvious drum part. Choose it yourself."
    return card(label("Drum part", role="heading"), picker, label(hint, role="small"))


def threshold_row(form_setup, title, name, value):
    number = label(str(value), role="bold")

    def moved(new_value):
        number.setText(str(new_value))
        form_setup.on_change(name, new_value)

    control = slider(SliderSetup(1, 127, value, moved))
    control.setObjectName(name)
    return row(label(title, role="small"), control, number)


def thresholds_card(form_setup, thresholds):
    counts = label(role="small")
    widget = card(
        row(
            label("Dynamics", role="heading"),
            None,
            toggle(
                ToggleSetup(
                    form_setup.theme,
                    thresholds.enabled,
                    partial(form_setup.on_change, "enabled"),
                )
            ),
        ),
        label("From MIDI velocity. Move the dividers to fit this file.", role="small"),
        threshold_row(form_setup, "Ghost up to", "ghost_max", thresholds.ghost_max),
        threshold_row(form_setup, "Accent from", "accent_min", thresholds.accent_min),
        counts,
    )
    return ThresholdsCard(widget, counts.setText)


def drums_card(drum_rows):
    return card(
        label("Drums found", role="heading"),
        *(
            row(
                label(drum_row.label),
                None,
                label(f"note {drum_row.pitches}", role="small"),
                label(str(drum_row.count), role="dim"),
                spacing=14,
            )
            for drum_row in drum_rows
        ),
        spacing=6,
    )


def mapping_changed(form_setup, pitch, drum):
    form_setup.on_change("mapping", PitchPick(pitch, drum))


def mapping_card(form_setup, unmapped_rows):
    choices = [Choice(None, "Ignore"), *(Choice(d.name, d.label) for d in DRUMS)]
    rows = []
    for unmapped_row in unmapped_rows:
        picker = combo(
            SegmentSetup(
                choices,
                unmapped_row.drum,
                partial(mapping_changed, form_setup, unmapped_row.pitch),
            )
        )
        picker.setObjectName(f"map {unmapped_row.pitch}")
        name = f"{unmapped_row.name} ({unmapped_row.pitch}) ×{unmapped_row.count}"
        if unmapped_row.suggestion and not unmapped_row.drum:
            name += f" · try {DRUM_BY_NAME[unmapped_row.suggestion].label}"
        rows.append(row(label(name), None, picker))
    if not rows:
        rows = [label("Every note has a place on the kit.", role="small")]
    return card(label("Notes not on the kit", role="heading"), *rows)
