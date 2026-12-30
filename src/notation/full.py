from itertools import pairwise

from src.notation.glyphs import (
    HEAD_RX,
    accent_shapes,
    flags,
    head_at,
    head_shapes,
    rest_shapes,
    roll_extension,
    roll_slashes,
    staff_shapes,
    sticking_shapes,
)
from src.notation.layout import (
    bar_line_x,
    note_x,
    notes_between,
)
from src.notation.rhythm import BeatInput, bar_groups
from src.notation.shapes import dot, line, path, text

STEM_TOP = -3.2
STEM_CLEAR = 1.8
BEAM_WIDTH = 0.42
BEAM_STEP = 0.68
STUB = 0.85


def chord_heads(chart_line, event, notes_by_id):
    x = note_x(chart_line, event.tick)
    return [head_at(x, notes_by_id[note_id]) for note_id in event.note_ids]


def stem_top(heads):
    return min(STEM_TOP, min(head.y for head in heads) - STEM_CLEAR)


def beam_lines(stems, events, top):
    for level, value in enumerate([8, 16, 32]):
        y = top + level * BEAM_STEP
        short = [event.value >= value for event in events]
        for (left, is_left), (right, is_right) in pairwise(zip(stems, short, strict=True)):
            if is_left and is_right:
                yield line(left, y, right, y, width=BEAM_WIDTH)
        for i, x in enumerate(stems):
            alone = short[i] and not (
                (i and short[i - 1]) or (i + 1 < len(short) and short[i + 1])
            )
            if level and alone:
                yield line(x, y, x - STUB if i else x + STUB, y, width=BEAM_WIDTH)


def group_shapes(chart_line, events, notes_by_id):
    sounding = [event for event in events if event.note_ids]
    chords = [chord_heads(chart_line, event, notes_by_id) for event in sounding]
    top = min((stem_top(heads) for heads in chords), default=STEM_TOP)
    stems = []
    for event, heads in zip(sounding, chords, strict=True):
        x = heads[0].x + HEAD_RX - 0.04
        stems.append(x)
        for head in heads:
            yield from head_shapes(head)
            if head.note.level == "accent":
                yield from accent_shapes(head.x, top - 0.85, head.note.id)
            if head.note.ornament == "roll":
                yield from roll_slashes(x, top + 1.0, head.note.id)
                yield from roll_extension(chart_line, head.note)
            if event.dots:
                yield dot(head.x + 1.0, head.y - 0.25)
        if event.value > 1:
            yield line(x, max(head.y for head in heads), x, top)
    if len(sounding) == 1 and sounding[0].value >= 8:
        yield from flags(stems[0], top, sounding[0].value)
    elif len(sounding) > 1 and all(event.value >= 8 for event in sounding):
        yield from beam_lines(stems, sounding, top)
    elif len(sounding) > 1:
        for x, event in zip(stems, sounding, strict=True):
            yield from flags(x, top, event.value)
    yield from rest_and_tuplet_shapes(chart_line, events, top)


def is_rolling(chart_line, tick):
    return any(
        note.ornament == "roll" and note.tick < tick < note.tick + note.span
        for note in chart_line.notes
    )


def rest_and_tuplet_shapes(chart_line, events, top):
    for event in events:
        if not event.note_ids and not is_rolling(chart_line, event.tick):
            x = note_x(chart_line, event.tick)
            yield from rest_shapes(x, event.value)
            if event.dots:
                yield dot(x + 0.8, 1.6)
    tuplet = next((event.tuplet for event in events if event.tuplet), None)
    if tuplet:
        left = note_x(chart_line, events[0].tick) - 0.2
        right = note_x(chart_line, events[-1].tick) + HEAD_RX + 0.2
        middle = (left + right) / 2
        y = top - 1.7
        yield path([(left, y + 0.45), (left, y), (middle - 0.8, y)], width=0.1)
        yield path([(middle + 0.8, y), (right, y), (right, y + 0.45)], width=0.1)
        yield text(middle, y + 0.45, str(tuplet), size=1.25, role="stem", anchor="middle")


def whole_rest(chart_line, position):
    middle = (bar_line_x(chart_line, position) + bar_line_x(chart_line, position + 1)) / 2
    yield from rest_shapes(middle, 1)


def bar_shapes(chart_line, position, notes_by_id):
    bar = chart_line.bars[position]
    beat_input = BeatInput(notes_between(chart_line.notes, [bar]), bar)
    if not beat_input.notes:
        if not is_rolling(chart_line, bar.start):
            yield from whole_rest(chart_line, position)
        return
    for events in bar_groups(beat_input):
        yield from group_shapes(chart_line, events, notes_by_id)


def line_shapes(chart_line):
    notes_by_id = {note.id: note for note in chart_line.notes}
    shapes = list(staff_shapes(chart_line))
    for position in range(len(chart_line.bars)):
        shapes += bar_shapes(chart_line, position, notes_by_id)
    if chart_line.show_sticking:
        for note in chart_line.notes:
            shapes += sticking_shapes(head_at(note_x(chart_line, note.tick), note))
    return shapes
