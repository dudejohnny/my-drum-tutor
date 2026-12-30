from dataclasses import make_dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from src.chart.drums import DRUM_BY_NAME, DRUMS
from src.ui.scale import on_scale, scaled
from src.ui.widgets import button, column, label, row, set_state

KitData = make_dataclass("KitData", ["drums", "keys"], frozen=True, slots=True)
KitRow = make_dataclass("KitRow", ["widget", "show", "hit", "frame"], frozen=True, slots=True)
KitPicture = make_dataclass(
    "KitPicture", ["widget", "hit", "frame", "point"], frozen=True, slots=True
)
PictureSetup = make_dataclass("PictureSetup", ["theme", "on_drum"], frozen=True, slots=True)
Pad = make_dataclass("Pad", ["drum", "x", "y", "radius", "label"], frozen=True, slots=True)
PadSpot = make_dataclass("PadSpot", ["center", "radius"], frozen=True, slots=True)

LIT_SECONDS = 0.18
PADS = [
    Pad("crash", 0.17, 0.18, 0.13, "Crash"),
    Pad("tom_1", 0.40, 0.28, 0.09, "Tom 1"),
    Pad("tom_2", 0.60, 0.28, 0.09, "Tom 2"),
    Pad("ride", 0.83, 0.21, 0.14, "Ride"),
    Pad("ride_bell", 0.83, 0.21, 0.05, "Bell"),
    Pad("hihat_closed", 0.12, 0.55, 0.1, "HH"),
    Pad("hihat_open", 0.12, 0.82, 0.075, "Open"),
    Pad("hihat_pedal", 0.30, 0.90, 0.065, "Pedal"),
    Pad("snare", 0.32, 0.65, 0.11, "Snare"),
    Pad("snare_rim", 0.47, 0.86, 0.065, "Rim"),
    Pad("cross_stick", 0.63, 0.86, 0.065, "Stick"),
    Pad("kick", 0.50, 0.55, 0.08, "Kick"),
    Pad("floor_tom", 0.77, 0.65, 0.12, "Floor"),
]


def key_text(drum, keys):
    return next((key for key, name in keys.items() if name == drum), "–")


def fading(lit, elapsed):
    return {drum: left - elapsed for drum, left in lit.items() if left > elapsed}


def make_kit_row():
    heading = label("YOUR KIT", role="caption")
    layout = row(spacing=6)
    widget = QWidget()
    widget.setObjectName("bare")
    widget.setLayout(column(heading, layout, spacing=6))
    chips = {}
    lit = {}

    def show(kit_data):
        for chip in chips.values():
            chip.setParent(None)
            chip.deleteLater()
        chips.clear()
        order = [drum.name for drum in DRUMS if drum.name in kit_data.drums]
        for name in order:
            chip = button(
                f"{DRUM_BY_NAME[name].label}\n{key_text(name, kit_data.keys)}", role="pad"
            )
            chips[name] = chip
            layout.addWidget(chip)

    def restyle(drum, on):
        chip = chips.get(drum)
        if chip:
            chip.setObjectName("lit" if on else "pad")
            set_state(chip, "lit" if on else "")

    def hit(drum):
        lit[drum] = LIT_SECONDS
        restyle(drum, True)

    def frame(elapsed):
        nonlocal lit
        remaining = fading(lit, elapsed)
        for drum in lit.keys() - remaining.keys():
            restyle(drum, False)
        lit = remaining

    return KitRow(widget, show, hit, frame)


def pad_center(widget, pad):
    size = min(widget.width(), widget.height())
    left = (widget.width() - size) / 2
    return PadSpot(QPointF(left + pad.x * size, pad.y * size), pad.radius * size)


def make_kit_picture(picture_setup):
    theme = picture_setup.theme
    widget = QWidget()
    widget.setObjectName("bare")
    on_scale(widget, lambda: widget.setMinimumSize(scaled(280), scaled(260)))
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    lit = {}

    def paint(event):
        with QPainter(widget) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            for pad in PADS:
                spot = pad_center(widget, pad)
                center, radius = spot.center, spot.radius
                on = pad.drum in lit
                painter.setPen(QPen(QColor(theme.line), 1.5))
                painter.setBrush(QColor(theme.accent if on else theme.raised))
                painter.drawEllipse(center, radius, radius)
                font = painter.font()
                font.setPixelSize(max(scaled(8), int(min(scaled(12), radius * 0.55))))
                font.setBold(True)
                painter.setFont(font)
                painter.setPen(QColor("white" if on else theme.dim))
                box = QRectF(center.x() - radius, center.y() - radius, 2 * radius, 2 * radius)
                if pad.drum == "ride":
                    box.translate(0, radius * 0.55)
                painter.drawText(box, Qt.AlignmentFlag.AlignCenter, pad.label)

    def clicked(event):
        for pad in reversed(PADS):
            spot = pad_center(widget, pad)
            center, radius = spot.center, spot.radius
            offset = event.position() - center
            if offset.x() ** 2 + offset.y() ** 2 <= radius**2:
                picture_setup.on_drum(pad.drum)
                return

    def hit(drum):
        lit[drum] = LIT_SECONDS
        widget.update()

    def frame(elapsed):
        nonlocal lit
        remaining = fading(lit, elapsed)
        if len(remaining) != len(lit):
            widget.update()
        lit = remaining

    def point(drum):
        return pad_center(widget, next(pad for pad in PADS if pad.drum == drum)).center

    widget.paintEvent = paint
    widget.mousePressEvent = clicked
    return KitPicture(widget, hit, frame, point)
