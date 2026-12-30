from dataclasses import make_dataclass
from functools import partial

from src.ui.scale import fixed_width
from src.ui.waveform import WaveData, WaveSetup, make_waveform
from src.ui.widgets import (
    Screen,
    box,
    button,
    card,
    column,
    label,
    line_edit,
    primary,
    row,
)

AlignSetup = make_dataclass(
    "AlignSetup",
    ["theme", "title", "subtitle", "on_offset", "on_play", "on_done"],
    frozen=True,
    slots=True,
)
AlignView = make_dataclass(
    "AlignView",
    ["peaks", "per_second", "offset", "bar_times", "seconds", "playhead", "playing"],
    frozen=True,
    slots=True,
)

NUDGES = [-100, -10, -1, 1, 10, 100]
ZOOM_SECONDS = 6.0


def time_text(seconds):
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)}:{rest:06.3f}"


def parse_time(text):
    minutes, _, seconds = text.strip().rpartition(":")
    parts = [minutes or "0", seconds]
    if all(part.replace(".", "", 1).isdigit() for part in parts):
        return int(float(parts[0])) * 60 + float(parts[1])
    return None


def make_align(align_setup):
    theme = align_setup.theme
    shown = None

    def pick(seconds):
        align_setup.on_offset(seconds)

    def typed(text):
        seconds = parse_time(text)
        if seconds is None or abs(seconds - shown.offset) < 0.0005:
            field.setText(time_text(shown.offset))
        else:
            align_setup.on_offset(seconds)

    def nudge(milliseconds):
        align_setup.on_offset(shown.offset + milliseconds / 1000)

    overview = make_waveform(WaveSetup(theme, pick, 100))
    zoom = make_waveform(WaveSetup(theme, pick, 220))
    field = line_edit("", typed)
    fixed_width(field, 130)
    play = primary("▶ Play with click and drums", align_setup.on_play)
    nudges = [button(f"{n:+} ms", partial(nudge, n)) for n in NUDGES]
    top = box(
        row(
            label("Align audio", role="title"),
            label(f"{align_setup.title} · {align_setup.subtitle}", role="dim"),
            None,
            primary("Done", align_setup.on_done),
            spacing=14,
            margins=14,
        ),
        role="header",
    )
    body = column(
        card(label("WHOLE RECORDING", role="caption"), overview.widget),
        card(
            label("AROUND BAR 1 · click or drag to set where bar 1 starts", role="caption"),
            zoom.widget,
        ),
        card(
            row(
                label("Bar 1 starts at"),
                field,
                None,
                *nudges,
                None,
                play,
            )
        ),
        label(
            "Play and listen: the click and the drum sounds should land on the recording. "
            "Nudges are heard at once.",
            role="small",
        ),
        None,
        spacing=12,
        margins=18,
    )
    widget = box(column(top, body, spacing=0))

    def show(align_view):
        nonlocal shown
        shown = align_view
        if not field.hasFocus():
            field.setText(time_text(align_view.offset))
        play.setText("■ Stop" if align_view.playing else "▶ Play with click and drums")
        common = (align_view.peaks, align_view.per_second, align_view.offset)
        overview.show(
            WaveData(
                *common, align_view.bar_times, 0.0, align_view.seconds, align_view.playhead
            )
        )
        start = align_view.offset - ZOOM_SECONDS / 3
        if align_view.playhead is not None:
            position = align_view.playhead - ZOOM_SECONDS / 3
            start = position - position % (ZOOM_SECONDS / 2)
        zoom.show(
            WaveData(*common, align_view.bar_times, start, ZOOM_SECONDS, align_view.playhead)
        )

    return Screen(widget, show)
