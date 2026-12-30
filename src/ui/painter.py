from dataclasses import make_dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainterPath, QPen

from src.notation.shapes import Ellipse, Line, Path, Text

PaintRequest = make_dataclass(
    "PaintRequest",
    ["painter", "shapes", "unit", "left", "top", "theme", "colors"],
    frozen=True,
    slots=True,
    kw_only=True,
)

ROLE_FIELDS = {
    "staff": "staff",
    "note": "note",
    "stem": "dim",
    "label": "dim",
    "section": "dim",
    "accent": "dim",
    "sticking": "dim",
}


def color_of(paint_request, shape):
    if shape.role in ("note", "accent") and shape.note_id in paint_request.colors:
        return QColor(paint_request.colors[shape.note_id])
    return QColor(getattr(paint_request.theme, ROLE_FIELDS[shape.role]))


def point(paint_request, x, y):
    unit = paint_request.unit
    return QPointF(paint_request.left + x * unit, paint_request.top + y * unit)


def pen(color, width):
    made = QPen(color, max(1.0, width))
    made.setCapStyle(Qt.PenCapStyle.FlatCap)
    made.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return made


def paint_line(paint_request, shape):
    painter = paint_request.painter
    painter.setPen(pen(color_of(paint_request, shape), shape.width * paint_request.unit))
    painter.drawLine(
        point(paint_request, shape.x1, shape.y1), point(paint_request, shape.x2, shape.y2)
    )


def paint_ellipse(paint_request, shape):
    painter, unit = paint_request.painter, paint_request.unit
    color = color_of(paint_request, shape)
    painter.save()
    painter.translate(point(paint_request, shape.x, shape.y))
    painter.rotate(shape.angle)
    painter.setPen(Qt.PenStyle.NoPen if shape.filled else pen(color, 0.14 * unit))
    painter.setBrush(color if shape.filled else Qt.BrushStyle.NoBrush)
    painter.drawEllipse(QPointF(0, 0), shape.rx * unit, shape.ry * unit)
    painter.restore()


def paint_path(paint_request, shape):
    painter = paint_request.painter
    color = color_of(paint_request, shape)
    first, *rest = shape.points
    made = QPainterPath(point(paint_request, *first))
    for x, y in rest:
        made.lineTo(point(paint_request, x, y))
    if shape.closed:
        made.closeSubpath()
    painter.setPen(
        Qt.PenStyle.NoPen if shape.filled else pen(color, shape.width * paint_request.unit)
    )
    painter.setBrush(color if shape.filled else Qt.BrushStyle.NoBrush)
    painter.drawPath(made)


def paint_text(paint_request, shape):
    painter = paint_request.painter
    font = QFont(painter.font())
    font.setPixelSize(max(6, round(shape.size * paint_request.unit)))
    font.setBold(shape.role in ("staff", "label", "sticking"))
    painter.setFont(font)
    painter.setPen(color_of(paint_request, shape))
    width = QFontMetricsF(font).horizontalAdvance(shape.text)
    shift = {"start": 0.0, "middle": width / 2, "end": width}[shape.anchor]
    at = point(paint_request, shape.x, shape.y)
    painter.drawText(QPointF(at.x() - shift, at.y()), shape.text)


PAINTERS = {Line: paint_line, Ellipse: paint_ellipse, Path: paint_path, Text: paint_text}


def paint_shapes(paint_request):
    for shape in paint_request.shapes:
        PAINTERS[type(shape)](paint_request, shape)


def alpha(color, value):
    made = QColor(color)
    made.setAlphaF(value)
    return made


def rounded(painter, rect, *, color, radius=6, border=None):
    painter.setPen(QPen(QColor(border), 1.5) if border else Qt.PenStyle.NoPen)
    painter.setBrush(color if isinstance(color, QColor) else QColor(color))
    painter.drawRoundedRect(QRectF(rect), radius, radius)
