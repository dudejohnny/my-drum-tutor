from dataclasses import make_dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter

from src.ui.painter import alpha, rounded
from src.ui.scale import canvas_of, current_scale, on_scale, scaled
from src.ui.widgets import label

MeterData = make_dataclass(
    "MeterData", ["offset", "on_time", "late", "color"], frozen=True, slots=True
)
Meter = make_dataclass("Meter", ["widget", "show"], frozen=True, slots=True)


def make_meter(theme):
    widget = label("")
    on_scale(widget, lambda: widget.setMinimumSize(scaled(220), scaled(30)))
    data = MeterData(None, 0.04, 0.14, theme.on_time)

    def paint(event):
        with QPainter(widget) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(current_scale().interface, current_scale().interface)
            width = canvas_of(widget).width()
            rounded(painter, QRectF(0, 6, width, 6), color=theme.line, radius=3)
            share = data.on_time / data.late
            zone = QRectF(width * (1 - share) / 2, 6, width * share, 6)
            painter.fillRect(zone, alpha(theme.on_time, 0.55))
            painter.fillRect(QRectF(width / 2 - 1, 2, 2, 14), QColor(theme.note))
            if data.offset is not None:
                part = min(max(data.offset / data.late, -1), 1)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(data.color))
                painter.drawEllipse(QPointF(width / 2 + part * (width / 2 - 5), 9), 5, 5)
            font = painter.font()
            font.setPixelSize(10)
            painter.setFont(font)
            painter.setPen(QColor(theme.dim))
            box = QRectF(0, 16, width, 14)
            painter.drawText(box, Qt.AlignmentFlag.AlignLeft, "early")
            painter.drawText(box, Qt.AlignmentFlag.AlignRight, "late")

    def show(meter_data):
        nonlocal data
        data = meter_data
        widget.update()

    widget.paintEvent = paint
    return Meter(widget, show)
