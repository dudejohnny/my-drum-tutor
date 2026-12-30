from dataclasses import field, make_dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPolygonF
from PySide6.QtWidgets import QWidget

from src.ui.painter import alpha, rounded
from src.ui.scale import canvas_of, current_scale, on_scale, scaled

SongMapData = make_dataclass(
    "SongMapData",
    [
        "bar_count",
        "sections",
        ("bar_colors", dict, field(default_factory=dict)),
        ("loop", object, None),
        ("current_bar", int, None),
    ],
    frozen=True,
    slots=True,
)
SongMap = make_dataclass("SongMap", ["widget", "show"], frozen=True, slots=True)


def make_song_map(theme):
    widget = QWidget()
    widget.setObjectName("bare")
    on_scale(widget, lambda: widget.setFixedHeight(scaled(30)))
    data = None

    def paint(event):
        if data is None:
            return
        width = canvas_of(widget).width() - 2
        step = width / data.bar_count
        with QPainter(widget) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(current_scale().interface, current_scale().interface)
            font = painter.font()
            font.setPixelSize(11)
            painter.setFont(font)
            for section in data.sections:
                left = 1 + section.first_bar * step
                size = (section.last_bar - section.first_bar + 1) * step
                rect = QRectF(left + 1, 7, size - 2, 18)
                rounded(painter, rect, color=theme.raised, radius=3)
                painter.setPen(QColor(theme.dim))
                painter.drawText(
                    rect.adjusted(6, -1, -2, 0),
                    Qt.AlignmentFlag.AlignVCenter,
                    painter.fontMetrics().elidedText(
                        section.name, Qt.TextElideMode.ElideRight, max(0, int(size) - 8)
                    ),
                )
            for bar_index, color in data.bar_colors.items():
                painter.fillRect(
                    QRectF(2 + bar_index * step, 24, max(1.0, step - 2), 3), QColor(color)
                )
            if data.loop:
                rect = QRectF(
                    1 + data.loop.first * step,
                    4,
                    (data.loop.last - data.loop.first + 1) * step,
                    24,
                )
                rounded(
                    painter, rect, color=alpha(theme.accent, 0.3), radius=4, border=theme.accent
                )
            if data.current_bar is not None:
                x = 1 + (data.current_bar + 0.5) * step
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(theme.note))
                painter.drawPolygon(
                    QPolygonF([QPointF(x - 5, 0), QPointF(x + 5, 0), QPointF(x, 6)])
                )

    def show(song_map_data):
        nonlocal data
        if song_map_data != data:
            data = song_map_data
            widget.update()

    widget.paintEvent = paint
    return SongMap(widget, show)
