from src.chart.timing import beats
from src.notation.glyphs import (
    accent_shapes,
    head_at,
    head_shapes,
    roll_extension,
    roll_slashes,
    staff_shapes,
    sticking_shapes,
)
from src.notation.layout import note_x, x_at
from src.notation.shapes import line


def beat_lines(chart_line):
    for bar in chart_line.bars:
        for tick in beats(bar):
            x = x_at(chart_line, tick)
            yield line(x, -2.2, x, 5.2, width=0.05, role="staff")


def note_shapes(chart_line, note):
    head = head_at(note_x(chart_line, note.tick), note)
    yield from head_shapes(head)
    if note.level == "accent":
        yield from accent_shapes(head.x, min(head.y, 0) - 1.6, note.id)
    if note.ornament == "roll":
        yield from roll_slashes(head.x, head.y - 2.1, note.id)
        yield from roll_extension(chart_line, note)
    if chart_line.show_sticking:
        yield from sticking_shapes(head)


def line_shapes(chart_line):
    shapes = [*beat_lines(chart_line), *staff_shapes(chart_line)]
    for note in chart_line.notes:
        shapes += note_shapes(chart_line, note)
    return shapes
