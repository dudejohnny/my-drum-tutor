from dataclasses import make_dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen

from src.chart.drums import DRUM_BY_NAME
from src.ui.painter import rounded
from src.ui.plots import plot_widget, small_font
from src.ui.theme import color_of_state

GridDot = make_dataclass("GridDot", ["at", "drum", "state"], frozen=True, slots=True)
GridData = make_dataclass(
    "GridData",
    ["dots", "lanes", "bar_seconds", "grid_seconds", "beats", "bars_per_row", "playhead"],
    frozen=True,
    slots=True,
    kw_only=True,
)
Grid = make_dataclass("Grid", ["widget", "show", "rows"], frozen=True, slots=True)

ROWS = 3
LEFT = 80


def first_row(grid_data):
    row_seconds = grid_data.bar_seconds * grid_data.bars_per_row
    current = int(max(grid_data.playhead or 0.0, 0.0) // row_seconds)
    return max(0, current - 1)


def make_free_grid(theme):
    data = None

    def draw_row(painter, rect, index):
        row_seconds = data.bar_seconds * data.bars_per_row
        start = index * row_seconds
        width = rect.width() - LEFT

        def x_of(seconds):
            return rect.left() + LEFT + (seconds - start) / row_seconds * width

        current = data.playhead is not None and start <= max(data.playhead, 0) < (
            start + row_seconds
        )
        if current:
            rounded(painter, rect, color=theme.raised, radius=8)
        painter.setPen(QColor(theme.dim))
        first_bar = index * data.bars_per_row + 1
        painter.drawText(
            QPointF(rect.left() + 8, rect.top() + 14),
            f"bars {first_bar}–{first_bar + data.bars_per_row - 1}",
        )
        top, bottom = rect.top() + 24, rect.bottom() - 6
        step = (bottom - top) / len(data.lanes)
        for number in range(round(row_seconds / data.grid_seconds) + 1):
            x = x_of(start + number * data.grid_seconds)
            painter.setPen(QPen(QColor(theme.line), 1))
            painter.drawLine(QPointF(x, top), QPointF(x, bottom))
        beat_seconds = data.bar_seconds / data.beats
        for number in range(data.beats * data.bars_per_row + 1):
            x = x_of(start + number * beat_seconds)
            strong = number % data.beats == 0
            painter.setPen(QPen(QColor(theme.staff), 2 if strong else 1))
            painter.drawLine(QPointF(x, top), QPointF(x, bottom))
            if number < data.beats * data.bars_per_row:
                painter.setPen(QColor(theme.dim))
                painter.drawText(QPointF(x + 4, top - 2), str(number % data.beats + 1))
        for i, drum in enumerate(data.lanes):
            y = top + step * (i + 0.5)
            painter.setPen(QPen(QColor(theme.staff), 1))
            painter.drawLine(QPointF(x_of(start), y), QPointF(x_of(start + row_seconds), y))
            painter.setPen(QColor(theme.dim))
            painter.drawText(QPointF(rect.left() + 8, y + 4), DRUM_BY_NAME[drum].label)
        painter.setPen(Qt.PenStyle.NoPen)
        slack = data.grid_seconds / 2
        for dot in data.dots:
            if start - slack <= dot.at < start + row_seconds - slack and dot.drum in data.lanes:
                y = top + step * (data.lanes.index(dot.drum) + 0.5)
                painter.setBrush(QColor(color_of_state(theme, dot.state)))
                painter.drawEllipse(QPointF(x_of(dot.at), y), 6.5, 6.5)
        if current and data.playhead >= 0:
            painter.fillRect(
                QRectF(x_of(data.playhead) - 1, top - 8, 2.5, bottom - top + 8),
                QColor(theme.note),
            )

    def draw(painter, widget):
        if data is None:
            return
        small_font(painter, 11)
        height = widget.height() / ROWS
        for i in range(ROWS):
            rect = QRectF(0, i * height + 2, widget.width() - 2, height - 6)
            draw_row(painter, rect, first_row(data) + i)

    widget = plot_widget(360, draw)

    def show(grid_data):
        nonlocal data
        data = grid_data
        widget.update()

    return Grid(widget, show, lambda: first_row(data))
