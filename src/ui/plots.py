from dataclasses import make_dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from src.ui.painter import rounded

LineData = make_dataclass(
    "LineData", ["theme", "values", "low", "high", "labels"], frozen=True, slots=True
)


def plot_widget(height, draw):
    widget = QWidget()
    widget.setObjectName("bare")
    widget.setMinimumHeight(height)

    def paint(event):
        with QPainter(widget) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            draw(painter, widget)

    widget.paintEvent = paint
    return widget


def small_font(painter, size=10):
    font = painter.font()
    font.setPixelSize(size)
    painter.setFont(font)


def line_plot(line_data, *, height=90):
    theme = line_data.theme

    def draw(painter, widget):
        values = line_data.values
        small_font(painter)
        left = 26
        bottom = widget.height() - (16 if line_data.labels else 6)
        span = line_data.high - line_data.low or 1

        def at(i, value):
            x = left + (widget.width() - left - 8) * (i + 0.5) / max(1, len(values))
            return QPointF(x, bottom - (bottom - 6) * (value - line_data.low) / span)

        for level in [line_data.low, (line_data.low + line_data.high) / 2, line_data.high]:
            y = at(0, level).y()
            painter.setPen(QPen(QColor(theme.line), 1, Qt.PenStyle.DotLine))
            painter.drawLine(QPointF(left, y), QPointF(widget.width(), y))
            painter.setPen(QColor(theme.dim))
            painter.drawText(QPointF(0, y + 4), f"{level:g}")
        points = [at(i, value) for i, value in enumerate(values) if value is not None]
        painter.setPen(QPen(QColor(theme.accent), 2))
        for first, second in zip(points, points[1:], strict=False):
            painter.drawLine(first, second)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.accent))
        for point in points:
            painter.drawEllipse(point, 3, 3)
        if points:
            painter.setBrush(QColor(theme.note))
            painter.drawEllipse(points[-1], 4, 4)
        painter.setPen(QColor(theme.dim))
        for i, text in enumerate(line_data.labels):
            if text:
                painter.drawText(QPointF(at(i, line_data.low).x() - 14, bottom + 13), text)

    return plot_widget(height, draw)


def percent_bar(theme, score, color):
    def draw(painter, widget):
        middle = widget.height() / 2
        rounded(painter, QRectF(0, middle - 3, widget.width(), 6), color=theme.line, radius=3)
        if score:
            width = widget.width() * score / 100
            rounded(painter, QRectF(0, middle - 3, width, 6), color=color, radius=3)

    widget = plot_widget(12, draw)
    widget.setMinimumWidth(80)
    return widget
