from dataclasses import make_dataclass

from src.chart.drums import DRUM_BY_NAME
from src.chart.model import bar_end
from src.notation.layout import PAD, bar_line_x, x_at, y_of
from src.notation.shapes import Ellipse, dot, line, path, text

NoteHead = make_dataclass("NoteHead", ["x", "y", "note"], frozen=True, slots=True)

HEAD_RX = 0.58
HEAD_RY = 0.44
CROSS = 0.46
STICKING_Y = 6.6
LABEL_Y = -5.6
ROLL_Y = -1.3


def head_at(x, note):
    return NoteHead(x, y_of(DRUM_BY_NAME[note.drum].step), note)


def cross(x, y, size, note_id):
    yield line(x - size, y - size, x + size, y + size, width=0.19, role="note", note_id=note_id)
    yield line(x - size, y + size, x + size, y - size, width=0.19, role="note", note_id=note_id)


def body(x, y, kind, note_id, scale=1.0):
    rx, ry, arm = HEAD_RX * scale, HEAD_RY * scale, CROSS * scale
    if kind in ("round", "slashed"):
        yield Ellipse(x, y, rx, ry, -20, True, "note", note_id)
    if kind == "slashed":
        yield line(x - 0.7, y + 0.7, x + 0.7, y - 0.7, width=0.16, role="note", note_id=note_id)
    if kind in ("cross", "circled"):
        yield from cross(x, y, arm * (0.8 if kind == "circled" else 1), note_id)
    if kind == "circled":
        yield Ellipse(x, y, 0.68 * scale, 0.68 * scale, 0, False, "note", note_id)
    if kind == "diamond":
        points = [(x - rx, y), (x, y - rx), (x + rx, y), (x, y + rx)]
        yield path(points, closed=True, filled=True, role="note", note_id=note_id)


def parentheses(note_head):
    for side in (-1, 1):
        x = note_head.x + side * 0.82
        y = note_head.y
        points = [(x, y - 0.62), (x + side * 0.28, y - 0.25), (x + side * 0.28, y + 0.25)]
        points.append((x, y + 0.62))
        yield path(points, width=0.13, role="note", note_id=note_head.note.id)


def grace_heads(note_head):
    note = note_head.note
    count = {"flam": 1, "drag": 2}.get(note.ornament, 0)
    spacing = 0.75 if count == 1 else 0.48
    kind = DRUM_BY_NAME[note.drum].head
    for i in range(count):
        x = note_head.x - 0.9 - i * spacing
        y = note_head.y
        yield from body(x, y, kind, note.id, 0.6)
        yield line(x + 0.33, y, x + 0.33, y - 1.7, width=0.1, role="note", note_id=note.id)
        yield line(
            x + 0.05, y - 0.7, x + 0.65, y - 1.25, width=0.1, role="note", note_id=note.id
        )


def head_shapes(note_head):
    note = note_head.note
    x, y = note_head.x, note_head.y
    yield from body(x, y, DRUM_BY_NAME[note.drum].head, note.id)
    if y <= -1:
        yield line(x - 0.85, -1, x + 0.85, -1, width=0.1, role="staff")
    if note.level == "ghost":
        yield from parentheses(note_head)
    yield from grace_heads(note_head)


def roll_slashes(x, y, note_id):
    for i in range(3):
        base = y + i * 0.42
        yield line(
            x - 0.45,
            base + 0.25,
            x + 0.45,
            base - 0.25,
            width=0.2,
            role="note",
            note_id=note_id,
        )


def roll_extension(chart_line, note):
    end = min(note.tick + note.span, bar_end(chart_line.bars[-1]) - 1)
    start_x, end_x = x_at(chart_line, note.tick) + 1.0, x_at(chart_line, end) - 0.6
    count = int((end_x - start_x) / 0.5)
    if count < 2:
        return
    points = [(start_x + i * 0.5, ROLL_Y + (i % 2) * 0.35) for i in range(count + 1)]
    yield path(points, width=0.12, role="note", note_id=note.id)


def accent_shapes(x, y, note_id):
    points = [(x - 0.55, y - 0.35), (x + 0.55, y), (x - 0.55, y + 0.35)]
    yield path(points, width=0.14, role="accent", note_id=note_id)


def sticking_shapes(note_head):
    note = note_head.note
    if note.sticking:
        yield text(
            note_head.x,
            STICKING_Y,
            note.sticking,
            size=1.25,
            role="sticking",
            note_id=note.id,
            anchor="middle",
        )


def flags(x, y, value):
    for i in range({8: 1, 16: 2, 32: 3}.get(value, 0)):
        top = y + i * 0.65
        yield path([(x, top), (x + 0.75, top + 0.6), (x + 0.6, top + 1.15)], width=0.17)


def rest_shapes(x, value):
    if value == 1:
        yield path(
            [(x - 0.6, 1), (x + 0.6, 1), (x + 0.6, 1.5), (x - 0.6, 1.5)],
            closed=True,
            filled=True,
        )
    elif value == 2:
        yield path(
            [(x - 0.6, 1.5), (x + 0.6, 1.5), (x + 0.6, 2), (x - 0.6, 2)],
            closed=True,
            filled=True,
        )
    elif value == 4:
        points = [(x - 0.2, 0.6), (x + 0.3, 1.3), (x - 0.2, 2), (x + 0.35, 2.75)]
        points += [(x - 0.25, 2.6), (x + 0.1, 3.4)]
        yield path(points, width=0.22)
    else:
        count = {8: 1, 16: 2, 32: 3}[value]
        yield line(x + 0.45, 1.2, x - 0.25, 1.2 + count * 0.8 + 0.8, width=0.13)
        for i in range(count):
            top = 1.35 + i * 0.8
            yield dot(x - 0.3 - i * 0.2, top, radius=0.23)
            yield line(x - 0.3 - i * 0.2, top + 0.15, x + 0.4 - i * 0.2, top - 0.1)


def time_signature(x, bar):
    for row, number in [(1.0, bar.numerator), (3.0, bar.denominator)]:
        yield text(x, row + 0.75, str(number), size=2.1, role="staff", anchor="middle")


def same_meter(bar_1, bar_2):
    return (bar_1.numerator, bar_1.denominator) == (bar_2.numerator, bar_2.denominator)


def staff_shapes(chart_line):
    right = bar_line_x(chart_line, len(chart_line.bars))
    for y in range(5):
        yield line(0.4, y, right, y, width=0.09, role="staff")
    for x, width in [(0.9, 0.42), (1.6, 0.42)]:
        yield line(x, 1, x, 3, width=width, role="staff")
    previous = chart_line.previous_bar
    for position, bar in enumerate(chart_line.bars):
        x = bar_line_x(chart_line, position)
        yield line(x, 0, x, 4, width=0.1, role="staff")
        yield text(x + 0.2, LABEL_Y, str(bar.index + 1), size=1.15, role="label")
        for section in chart_line.sections:
            if section.first_bar == bar.index:
                yield text(x + 2.4, LABEL_Y, section.name, size=1.3, role="section")
        if previous is None or not same_meter(previous, bar):
            at = 2.8 if position == 0 else x + PAD * 0.32
            yield from time_signature(at, bar)
        previous = bar
    yield line(right, 0, right, 4, width=0.1, role="staff")
