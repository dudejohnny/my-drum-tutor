from dataclasses import make_dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from src.ui.painter import alpha, rounded

LineData = make_dataclass(
    "LineData", ["theme", "values", "low", "high", "labels"], frozen=True, slots=True
)
HistogramData = make_dataclass(
    "HistogramData", ["theme", "bins", "on_time", "late"], frozen=True, slots=True
)
BarGridData = make_dataclass(
    "BarGridData", ["theme", "scores", "bar_count", "on_bar"], frozen=True, slots=True
)

StairData = make_dataclass("StairData", ["theme", "values"], frozen=True, slots=True)

BARS_PER_ROW = 32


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


def histogram(histogram_data, *, height=110):
    theme = histogram_data.theme
    on_time, late = histogram_data.on_time, histogram_data.late

    def draw(painter, widget):
        small_font(painter)
        bins = histogram_data.bins
        width, bottom = widget.width(), widget.height() - 16
        step = width / len(bins)
        zone = width * on_time / late
        painter.fillRect(
            QRectF((width - zone) / 2, 0, zone, bottom), alpha(theme.on_time, 0.12)
        )
        highest = max(bins, default=0) or 1
        for i, count in enumerate(bins):
            middle = (i + 0.5) / len(bins) * 2 * late - late
            color = theme.on_time
            if abs(middle) > on_time:
                color = theme.early if middle < 0 else theme.late
            size = max(1.5 if count else 0.5, (bottom - 4) * count / highest)
            rect = QRectF(i * step + 1, bottom - size, max(1.0, step - 2), size)
            rounded(painter, rect, color=color, radius=2)
        painter.setPen(QPen(QColor(theme.note), 1, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(width / 2, 0), QPointF(width / 2, bottom))
        painter.setPen(QColor(theme.dim))
        box = QRectF(0, bottom + 2, width, 14)
        milliseconds = round(late * 1000)
        painter.drawText(box, Qt.AlignmentFlag.AlignLeft, f"−{milliseconds} ms early")
        painter.drawText(box, Qt.AlignmentFlag.AlignHCenter, "on time")
        painter.drawText(box, Qt.AlignmentFlag.AlignRight, f"+{milliseconds} ms late")

    return plot_widget(height, draw)


def bar_color(theme, bar_score):
    if bar_score.score >= 85:
        return theme.on_time
    return theme.missed if bar_score.missed > bar_score.early_late else theme.late


def cell_rect(index, *, width):
    size = (width - 4) / BARS_PER_ROW
    row, column = divmod(index, BARS_PER_ROW)
    return QRectF(column * size + 2, row * (size + 18) + 16, size - 4, size - 4)


def bar_grid(bar_grid_data):
    theme = bar_grid_data.theme
    scores = {score.bar_index: score for score in bar_grid_data.scores}

    def draw(painter, widget):
        small_font(painter)
        for index in range(bar_grid_data.bar_count):
            rect = cell_rect(index, width=widget.width())
            found = scores.get(index)
            color = QColor(theme.raised)
            if found:
                color = QColor(bar_color(theme, found))
                color.setAlphaF(1.0 if found.score >= 95 or found.score < 85 else 0.65)
            rounded(painter, rect, color=color, radius=4)
            if index % 8 == 0:
                painter.setPen(QColor(theme.dim))
                painter.drawText(QPointF(rect.left(), rect.top() - 4), str(index + 1))
        rows = (bar_grid_data.bar_count - 1) // BARS_PER_ROW + 1
        size = (widget.width() - 4) / BARS_PER_ROW
        height = int(rows * (size + 18) + 20)
        if widget.minimumHeight() != height:
            widget.setMinimumHeight(height)

    widget = plot_widget(80, draw)

    def point(index):
        return cell_rect(index, width=widget.width()).center()

    def clicked(event):
        for index in range(bar_grid_data.bar_count):
            if cell_rect(index, width=widget.width()).contains(event.position()):
                bar_grid_data.on_bar(index)
                return

    widget.mousePressEvent = clicked
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.bar_point = point
    return widget


def stairs(stair_data, *, height=200):
    theme = stair_data.theme
    values = stair_data.values

    def draw(painter, widget):
        small_font(painter, 11)
        low, high = min(values), max(values)
        span = high - low or 1
        step = (widget.width() - 24) / len(values)
        bottom = widget.height() - 20

        def y(value):
            return bottom - 8 - (bottom - 30) * (value - low) / span

        painter.setPen(QPen(QColor(theme.accent), 2.5))
        for i, value in enumerate(values):
            x = 12 + i * step
            painter.drawLine(QPointF(x, y(value)), QPointF(x + step, y(value)))
            if i:
                painter.drawLine(QPointF(x, y(values[i - 1])), QPointF(x, y(value)))
        painter.setPen(QColor(theme.note))
        painter.drawText(QPointF(12, y(values[0]) - 8), f"{values[0]:.0f}")
        if len(values) > 1:
            painter.drawText(
                QPointF(widget.width() - 36, y(values[-1]) - 8), f"{values[-1]:.0f}"
            )
        painter.setPen(QColor(theme.line))
        painter.drawLine(QPointF(12, bottom + 2), QPointF(widget.width() - 12, bottom + 2))
        painter.setPen(QColor(theme.dim))
        box = QRectF(12, bottom + 5, widget.width() - 24, 14)
        painter.drawText(box, Qt.AlignmentFlag.AlignLeft, f"{values[0]:.0f} BPM")
        painter.drawText(box, Qt.AlignmentFlag.AlignRight, f"{values[-1]:.0f} BPM")

    return plot_widget(height, draw)
