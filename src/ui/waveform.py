from dataclasses import make_dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen

from src.ui.plots import plot_widget, small_font

WaveData = make_dataclass(
    "WaveData",
    ["peaks", "per_second", "offset", "bar_times", "start", "seconds", "playhead"],
    frozen=True,
    slots=True,
)
Waveform = make_dataclass("Waveform", ["widget", "show", "x_of"], frozen=True, slots=True)
WaveSetup = make_dataclass("WaveSetup", ["theme", "on_pick", "height"], frozen=True, slots=True)


def make_waveform(wave_setup):
    theme = wave_setup.theme
    data = None

    def x_in(canvas, seconds):
        return (seconds - data.start) / data.seconds * canvas.width()

    def x_of(seconds):
        return x_in(widget, seconds)

    def draw(painter, plot):
        if data is None:
            return
        small_font(painter)
        width, middle = int(plot.width()), (plot.height() - 14) / 2
        painter.setPen(QPen(QColor(theme.dim), 1))
        for x in range(width):
            low = int((data.start + data.seconds * x / width) * data.per_second)
            high = int((data.start + data.seconds * (x + 1) / width) * data.per_second)
            part = data.peaks[max(low, 0) : max(high, low + 1, 0)]
            size = max(part, default=0.0) * middle
            painter.drawLine(QPointF(x, middle - size), QPointF(x, middle + size + 1))
        labelled = data.seconds < 30
        for number, seconds in enumerate(data.bar_times, start=1):
            x = x_in(plot, seconds)
            if labelled and 0 <= x <= width:
                painter.setPen(QPen(QColor(theme.line), 1, Qt.PenStyle.DashLine))
                painter.drawLine(QPointF(x, 0), QPointF(x, 2 * middle))
                painter.setPen(QColor(theme.dim))
                painter.drawText(QPointF(x + 3, plot.height() - 3), f"bar {number}")
        painter.fillRect(
            QRectF(x_in(plot, data.offset) - 1, 0, 3, 2 * middle), QColor(theme.accent)
        )
        if data.playhead is not None:
            painter.fillRect(
                QRectF(x_in(plot, data.playhead), 0, 2, 2 * middle), QColor(theme.note)
            )

    widget = plot_widget(wave_setup.height, draw)
    widget.setCursor(Qt.CursorShape.CrossCursor)

    def pick(event):
        if data is not None:
            seconds = data.start + event.position().x() / widget.width() * data.seconds
            wave_setup.on_pick(max(0.0, seconds))

    widget.mousePressEvent = pick
    widget.mouseMoveEvent = pick

    def show(wave_data):
        nonlocal data
        data = wave_data
        widget.update()

    return Waveform(widget, show, x_of)
