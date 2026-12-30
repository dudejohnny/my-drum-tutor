from dataclasses import field, make_dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QSizePolicy, QWidget

from src.chart.drums import DRUM_BY_NAME
from src.chart.model import bar_end
from src.chart.timing import bar_at
from src.notation.glyphs import body
from src.notation.layout import (
    BOTTOM,
    TOP,
    ChartLine,
    bar_line_x,
    line_bars,
    note_x,
    notes_between,
    tick_at_x,
    x_at,
    y_of,
)
from src.notation.shapes import line, text
from src.ui.painter import PaintRequest, alpha, paint_shapes, rounded
from src.ui.scale import current_scale, on_scale
from src.ui.theme import color_of_state

ChartData = make_dataclass(
    "ChartData",
    ["chart", "line_shapes", "style", "bars_per_line", "notation_scale", "show_sticking"],
    frozen=True,
    slots=True,
    kw_only=True,
)
ExtraMark = make_dataclass("ExtraMark", ["tick", "drum"], frozen=True, slots=True)
Shadow = make_dataclass("Shadow", ["tick", "drum", "strength"], frozen=True, slots=True)
ChartMarks = make_dataclass(
    "ChartMarks",
    [
        ("states", dict, field(default_factory=dict)),
        ("extras", list, field(default_factory=list)),
        ("shadows", list, field(default_factory=list)),
        ("playhead", float, None),
        ("loop", object, None),
        ("loop_label", str, ""),
        ("selected", int, None),
        ("outlined", object, None),
    ],
    frozen=True,
    slots=True,
)
ChartViewSetup = make_dataclass(
    "ChartViewSetup",
    ["theme", "on_bar", ("on_note", object, None)],
    frozen=True,
    slots=True,
)
ChartView = make_dataclass(
    "ChartView",
    ["widget", "show", "mark", "renders", "first_row", "bar_point", "note_point"],
    frozen=True,
    slots=True,
)
LineKey = make_dataclass(
    "LineKey", ["states", "extras", "width", "height", "ratio"], frozen=True, slots=True
)
RowsView = make_dataclass("RowsView", ["first", "count", "current"], frozen=True, slots=True)
CachedLine = make_dataclass("CachedLine", ["key", "pixmap"], frozen=True, slots=True)

UNIT = 10.0
GUTTER = 26
ROW_UNITS = BOTTOM - TOP
MINIMUM_UNITS = 30
PLACE_STEPS = 5.4


def rows_visible(height, row_height):
    return max(1, int(height // row_height))


def first_row_for(current, *, rows, count):
    return min(max(current - (rows - 1) // 2, 0), max(0, count - rows))


def line_index(lines, tick):
    for i, bars in enumerate(lines):
        if tick < bar_end(bars[-1]):
            return i
    return len(lines) - 1


def state_marks(state, x, y, note_id):
    if state in ("early", "late"):
        sign, shift = ("‹", -1.15) if state == "early" else ("›", 1.15)
        yield text(
            x + shift, y + 0.6, sign, size=2.0, role="note", note_id=note_id, anchor="middle"
        )
    elif state in ("soft", "loud"):
        sign = "–" if state == "soft" else "+"
        yield text(
            x + 0.2, y - 0.75, sign, size=1.7, role="note", note_id=note_id, anchor="middle"
        )
    elif state == "missed":
        yield line(
            x - 0.75, y + 0.75, x + 0.75, y - 0.75, width=0.26, role="note", note_id=note_id
        )


def note_anchors(shapes):
    anchors = {}
    for shape in shapes:
        if shape.note_id is None or shape.note_id in anchors:
            continue
        if hasattr(shape, "rx"):
            anchors[shape.note_id] = shape.x, shape.y
        elif hasattr(shape, "x1"):
            anchors[shape.note_id] = (shape.x1 + shape.x2) / 2, (shape.y1 + shape.y2) / 2
        elif hasattr(shape, "points"):
            xs, ys = zip(*shape.points, strict=True)
            anchors[shape.note_id] = sum(xs) / len(xs), sum(ys) / len(ys)
    return anchors


def extra_shapes(chart_line, extra_mark, number):
    note_id = f"extra {number}"
    x = note_x(chart_line, extra_mark.tick)
    drum = DRUM_BY_NAME[extra_mark.drum]
    yield from body(x, y_of(drum.step), drum.head, note_id)
    yield text(
        x, PLACE_STEPS + 0.6, "+", size=1.7, role="note", note_id=note_id, anchor="middle"
    )


def make_chart_view(chart_view_setup):
    theme = chart_view_setup.theme
    widget = QWidget()
    widget.setObjectName("bare")
    widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    data = None
    marks = ChartMarks()
    cache = {}
    anchors = {}
    scroll = 0
    renders = 0

    def unit():
        percent = data.notation_scale if data else 100
        return UNIT * current_scale().window * percent / 100

    def width_units():
        return max(MINIMUM_UNITS, (widget.width() - GUTTER) / unit())

    def lines():
        return line_bars(data.chart.bars, data.bars_per_line)

    def chart_line(index, grouped):
        bars = grouped[index]
        width = width_units()
        if len(bars) < data.bars_per_line:
            width = max(MINIMUM_UNITS, width * len(bars) / data.bars_per_line)
        previous = grouped[index - 1][-1] if index else None
        return ChartLine(
            bars,
            notes_between(data.chart.notes, bars),
            data.chart.sections,
            width,
            data.show_sticking,
            previous,
        )

    def row_height():
        return ROW_UNITS * unit()

    def view_rows():
        count = len(lines())
        rows = rows_visible(widget.height() - 3, row_height())
        current = line_index(lines(), marks.playhead if marks.playhead is not None else 0)
        start = first_row_for(current, rows=rows, count=count)
        return RowsView(min(max(start + scroll, 0), max(0, count - rows)), rows, current)

    def row_top(row, rows):
        spare = max(0.0, widget.height() - rows * row_height())
        return 3 + row * (row_height() + min(spare / rows, 2 * unit()))

    def line_extras(made):
        low, high = made.bars[0].start, bar_end(made.bars[-1])
        return tuple((m.tick, m.drum) for m in marks.extras if low <= m.tick < high)

    def render(index, made, key):
        nonlocal renders
        renders += 1
        ratio = key.ratio
        pixmap = QPixmap(int(widget.width() * ratio), int(row_height() * ratio))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        shapes = list(data.line_shapes(made))
        found = note_anchors(shapes)
        anchors[index] = found
        colors = {
            note_id: color_of_state(theme, state) for note_id, state in marks.states.items()
        }
        for note in made.notes:
            state = marks.states.get(note.id)
            if state and note.id in found:
                shapes += state_marks(state, *found[note.id], note.id)
        for number, (tick, drum) in enumerate(key.extras):
            added = list(extra_shapes(made, ExtraMark(tick, drum), number))
            shapes += added
            colors[f"extra {number}"] = theme.missed
        with QPainter(pixmap) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
            paint_shapes(
                PaintRequest(
                    painter=painter,
                    shapes=shapes,
                    unit=unit(),
                    left=GUTTER,
                    top=-TOP * unit(),
                    theme=theme,
                    colors=colors,
                )
            )
        cache[index] = CachedLine(key, pixmap)

    def cached(index, made):
        key = LineKey(
            tuple((note.id, marks.states.get(note.id)) for note in made.notes),
            line_extras(made),
            widget.width(),
            int(row_height()),
            widget.devicePixelRatioF(),
        )
        if index not in cache or cache[index].key != key:
            render(index, made, key)
        return cache[index].pixmap

    def x_of(x):
        return GUTTER + x * unit()

    def y_in(top, y):
        return top + (y - TOP) * unit()

    def paint_bar_box(painter, made, top, position):
        left = x_of(bar_line_x(made, position))
        right = x_of(bar_line_x(made, position + 1))
        return QRectF(left, y_in(top, -4.6), right - left, 10.2 * unit())

    def paint_loop(painter, made, top):
        loop = marks.loop
        if loop is None:
            return
        inside = [i for i, bar in enumerate(made.bars) if loop.first <= bar.index <= loop.last]
        if not inside:
            return
        first = paint_bar_box(painter, made, top, inside[0])
        last = paint_bar_box(painter, made, top, inside[-1])
        rect = first.united(last)
        painter.fillRect(rect, alpha(theme.accent, 0.13))
        painter.setPen(QColor(theme.accent))
        for x, side, shown in [
            (rect.left(), 1, made.bars[inside[0]].index == loop.first),
            (rect.right(), -1, made.bars[inside[-1]].index == loop.last),
        ]:
            if shown:
                painter.fillRect(
                    QRectF(x - 1.5, rect.top(), 3, rect.height()), QColor(theme.accent)
                )
                for y in (rect.top(), rect.bottom() - 3):
                    painter.fillRect(QRectF(x, y, side * unit(), 3), QColor(theme.accent))
        if marks.loop_label and made.bars[inside[0]].index == loop.first:
            font = painter.font()
            font.setPixelSize(max(9, int(1.15 * unit())))
            font.setBold(True)
            painter.setFont(font)
            width = painter.fontMetrics().horizontalAdvance(marks.loop_label) + 18
            pill = QRectF(rect.left() + unit(), y_in(top, 5.9), width, 1.5 * unit() + 3)
            rounded(painter, pill, color=theme.accent, radius=pill.height() / 2)
            painter.setPen(QColor("white"))
            painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, marks.loop_label)

    def paint_selected(painter, made, top):
        for position, bar in enumerate(made.bars):
            box = paint_bar_box(painter, made, top, position)
            if bar.index == marks.selected:
                painter.fillRect(box, alpha(theme.accent, 0.08))
            if marks.outlined is not None and bar.index in marks.outlined:
                rounded(
                    painter,
                    box.adjusted(2, 2, -2, -2),
                    color=QColor(0, 0, 0, 0),
                    border=theme.missed,
                )

    def paint_shadows(painter, made, top):
        low, high = made.bars[0].start, bar_end(made.bars[-1])
        for number, shadow in enumerate(marks.shadows):
            if not low <= shadow.tick < high:
                continue
            drum = DRUM_BY_NAME[shadow.drum]
            shapes = list(
                body(note_x(made, shadow.tick) + 0.9, y_of(drum.step), drum.head, number)
            )
            color = alpha(theme.missed, 0.75 * shadow.strength).name(QColor.NameFormat.HexArgb)
            paint_shapes(
                PaintRequest(
                    painter=painter,
                    shapes=shapes,
                    unit=unit(),
                    left=GUTTER,
                    top=top - TOP * unit(),
                    theme=theme,
                    colors={number: color},
                )
            )

    def paint_playhead(painter, made, top):
        x = x_of(x_at(made, marks.playhead))
        painter.fillRect(
            QRectF(x - 5, y_in(top, -4.6), 10, 10.6 * unit()), alpha(theme.accent, 0.28)
        )
        painter.fillRect(
            QRectF(x - 1.25, y_in(top, -4.9), 2.5, 11 * unit()), QColor(theme.note)
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.note))
        painter.drawEllipse(QPointF(x, y_in(top, -4.9)), 0.5 * unit(), 0.5 * unit())

    def paint(event):
        if data is None:
            return
        with QPainter(widget) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            grouped = lines()
            rows_view = view_rows()
            first, rows, current = rows_view.first, rows_view.count, rows_view.current
            for row, index in enumerate(range(first, min(first + rows, len(grouped)))):
                top = row_top(row, rows)
                made = chart_line(index, grouped)
                if marks.playhead is not None and index == current:
                    rect = QRectF(2, y_in(top, -5.1), widget.width() - 4, 11.6 * unit())
                    rounded(painter, rect, color=theme.panel, radius=8)
                paint_selected(painter, made, top)
                paint_loop(painter, made, top)
                painter.drawPixmap(QPointF(0, top), cached(index, made))
                painter.setPen(QColor(theme.dim))
                font = painter.font()
                font.setPixelSize(max(9, int(1.3 * unit())))
                painter.setFont(font)
                painter.drawText(
                    QRectF(0, y_in(top, 0), GUTTER - 4, 4 * unit()),
                    Qt.AlignmentFlag.AlignCenter,
                    str(index + 1),
                )
                paint_shadows(painter, made, top)
                if marks.playhead is not None and index == current:
                    paint_playhead(painter, made, top)

    def clicked(event):
        if data is None:
            return
        grouped = lines()
        rows_view = view_rows()
        first, rows = rows_view.first, rows_view.count
        x, y = event.position().x(), event.position().y()
        row = max((r for r in range(rows) if row_top(r, rows) <= y), default=0)
        index = first + row
        if index >= len(grouped):
            return
        made = chart_line(index, grouped)
        at_x, at_y = (x - GUTTER) / unit(), (y - row_top(row, rows)) / unit() + TOP
        if chart_view_setup.on_note:
            for note_id, (note_x_found, note_y) in anchors.get(index, {}).items():
                if abs(note_x_found - at_x) < 0.8 and abs(note_y - at_y) < 0.6:
                    chart_view_setup.on_note(note_id)
                    return
        chart_view_setup.on_bar(bar_at(made.bars, tick_at_x(made, at_x)).index)

    def wheel(event):
        nonlocal scroll
        if data is None:
            return
        rows_view = view_rows()
        first, rows = rows_view.first, rows_view.count
        step = -1 if event.angleDelta().y() > 0 else 1
        if 0 <= first + step <= max(0, len(lines()) - rows):
            scroll += step
            widget.update()

    def refit():
        cache.clear()
        anchors.clear()
        widget.setMinimumHeight(int(row_height()))
        widget.update()

    def show(chart_data):
        nonlocal data, scroll
        data, scroll = chart_data, 0
        refit()

    def mark(chart_marks):
        nonlocal marks, scroll
        if chart_marks.playhead != marks.playhead:
            scroll = 0
        marks = chart_marks
        widget.update()

    def bar_point(bar_index):
        grouped = lines()
        rows_view = view_rows()
        first, rows = rows_view.first, rows_view.count
        for row, index in enumerate(range(first, min(first + rows, len(grouped)))):
            made = chart_line(index, grouped)
            for position, bar in enumerate(made.bars):
                if bar.index == bar_index:
                    middle = (bar_line_x(made, position) + bar_line_x(made, position + 1)) / 2
                    return QPointF(x_of(middle), y_in(row_top(row, rows), -3.4))

    def note_point(note_id):
        rows_view = view_rows()
        first, rows = rows_view.first, rows_view.count
        for index, found in anchors.items():
            if note_id in found and first <= index < first + rows:
                x, y = found[note_id]
                return QPointF(x_of(x), y_in(row_top(index - first, rows), y))

    on_scale(widget, refit)
    widget.paintEvent = paint
    widget.mousePressEvent = clicked
    widget.wheelEvent = wheel
    widget.chart_view = ChartView(
        widget, show, mark, lambda: renders, lambda: view_rows().first, bar_point, note_point
    )
    return widget.chart_view
