import sys
from dataclasses import make_dataclass, replace

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap, QTransform
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.ui.scale import add_gap, on_scale, scaled

Screen = make_dataclass(
    "Screen",
    [
        "widget",
        ("show", object, None),
        ("frame", object, None),
        ("actions", object, None),
        ("close", object, None),
    ],
    frozen=True,
    slots=True,
)
Choice = make_dataclass("Choice", ["value", "label"], frozen=True, slots=True)
AvatarRequest = make_dataclass(
    "AvatarRequest", ["name", "color", "size"], frozen=True, slots=True
)
GearRequest = make_dataclass("GearRequest", ["color", "size"], frozen=True, slots=True)
SegmentSetup = make_dataclass(
    "SegmentSetup", ["choices", "current", "on_change"], frozen=True, slots=True
)
SliderSetup = make_dataclass(
    "SliderSetup", ["low", "high", "value", "on_change"], frozen=True, slots=True
)
ToggleSetup = make_dataclass(
    "ToggleSetup", ["theme", "on", "on_change"], frozen=True, slots=True
)

GEAR_TEETH = 8
GEAR_UNITS = 100
NO_FOCUS = Qt.FocusPolicy.NoFocus


def keys_text(keys):
    return keys.replace("Ctrl+", "Cmd+") if sys.platform == "darwin" else keys


def label(text="", *, role="", wrap=False):
    widget = QLabel(text)
    widget.setObjectName(role)
    widget.setWordWrap(wrap)
    return widget


def set_state(widget, state):
    widget.setProperty("state", state)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def button(text, on_click=None, *, role="", tip="", focus=False):
    widget = QPushButton(text)
    widget.setObjectName(role)
    if not focus:
        widget.setFocusPolicy(NO_FOCUS)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.setToolTip(tip)
    if on_click:
        widget.clicked.connect(lambda checked=False: on_click())
    return widget


def primary(text, on_click=None, **options):
    return button(text, on_click, role="primary", **options)


def fill(layout, items):
    for item in items:
        if item is None:
            layout.addStretch()
        elif isinstance(item, int):
            add_gap(layout, item)
        elif isinstance(item, QWidget):
            layout.addWidget(item)
        else:
            layout.addLayout(item)
    return layout


def spaced(layout, *, spacing, margins=0):
    def apply():
        margin = scaled(margins)
        layout.setContentsMargins(margin, margin, margin, margin)
        layout.setSpacing(scaled(spacing))

    return on_scale(layout, apply)


def row(*items, spacing=8, margins=0):
    layout = QHBoxLayout()
    return fill(spaced(layout, spacing=spacing, margins=margins), items)


def column(*items, spacing=8, margins=0):
    layout = QVBoxLayout()
    return fill(spaced(layout, spacing=spacing, margins=margins), items)


def box(layout, *, role="bare"):
    widget = QFrame() if role != "bare" else QWidget()
    widget.setObjectName(role)
    widget.setLayout(layout)
    return widget


def card(*items, spacing=8, margins=16):
    return box(column(*items, spacing=spacing, margins=margins), role="card")


def clear(layout):
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget:
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()
        elif item.layout():
            clear(item.layout())


def rule():
    widget = QFrame()
    widget.setObjectName("rule")
    widget.setFixedHeight(1)
    return widget


def scroll(widget):
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(widget)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    return area


def segmented(segment_setup):
    widget = QWidget()
    widget.setObjectName("bare")
    group = QButtonGroup(widget)
    layout = spaced(QHBoxLayout(widget), spacing=2)
    for choice in segment_setup.choices:
        item = button(choice.label, role="segment")
        item.setCheckable(True)
        item.setChecked(choice.value == segment_setup.current)
        item.clicked.connect(
            lambda checked=False, value=choice.value: segment_setup.on_change(value)
        )
        group.addButton(item)
        layout.addWidget(item)
    widget.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    return widget


def toggle(toggle_setup):
    theme = toggle_setup.theme
    widget = QPushButton()
    widget.setCheckable(True)
    widget.setChecked(toggle_setup.on)
    widget.setFocusPolicy(NO_FOCUS)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    on_scale(widget, lambda: widget.setFixedSize(scaled(36), scaled(20)))

    def paint(event):
        with QPainter(widget) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(widget.width() / 36, widget.height() / 20)
            painter.setPen(Qt.PenStyle.NoPen)
            on = widget.isChecked()
            painter.setBrush(QColor(theme.accent if on else theme.staff))
            painter.drawRoundedRect(QRectF(0, 0, 36, 20), 10, 10)
            painter.setBrush(QColor("white"))
            painter.drawEllipse(QRectF(18 if on else 2, 2, 16, 16))

    widget.paintEvent = paint
    widget.clicked.connect(lambda checked: toggle_setup.on_change(checked))
    return widget


def slider(slider_setup):
    widget = QSlider(Qt.Orientation.Horizontal)
    widget.setRange(slider_setup.low, slider_setup.high)
    widget.setValue(slider_setup.value)
    widget.setFocusPolicy(NO_FOCUS)
    widget.valueChanged.connect(slider_setup.on_change)
    return widget


def combo(segment_setup):
    widget = QComboBox()
    widget.setFocusPolicy(NO_FOCUS)
    for choice in segment_setup.choices:
        widget.addItem(choice.label, choice.value)
    values = [choice.value for choice in segment_setup.choices]
    if segment_setup.current in values:
        widget.setCurrentIndex(values.index(segment_setup.current))
    widget.activated.connect(
        lambda index: segment_setup.on_change(segment_setup.choices[index].value)
    )
    return widget


def number(slider_setup):
    widget = QSpinBox()
    widget.setRange(slider_setup.low, slider_setup.high)
    widget.setValue(slider_setup.value)
    widget.setKeyboardTracking(False)
    widget.valueChanged.connect(slider_setup.on_change)
    return widget


def line_edit(text, on_done, *, placeholder=""):
    widget = QLineEdit(text)
    widget.setPlaceholderText(placeholder)
    widget.editingFinished.connect(lambda: on_done(widget.text()))
    return widget


def avatar(avatar_request):
    size = avatar_request.size
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    with QPainter(pixmap) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(avatar_request.color))
        painter.drawEllipse(QRectF(0, 0, size, size))
        font = painter.font()
        font.setPixelSize(int(size * 0.55))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("white"))
        letter = avatar_request.name[:1].upper()
        painter.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, letter)
    return pixmap


def with_icon(widget, draw, request, *, shown):
    def apply():
        drawn = draw(replace(request, size=scaled(request.size)))
        widget.setIcon(QIcon(drawn))
        widget.setIconSize(QSize(scaled(shown), scaled(shown)))

    return on_scale(widget, apply)


def gear_path():
    tooth = QPainterPath(QPointF(-8, -48))
    for x, y in [(8, -48), (12, -20), (-12, -20)]:
        tooth.lineTo(x, y)
    tooth.closeSubpath()
    path = QPainterPath()
    path.addEllipse(QPointF(0, 0), 33, 33)
    for number in range(GEAR_TEETH):
        path = path.united(QTransform().rotate(360 * number / GEAR_TEETH).map(tooth))
    hole = QPainterPath()
    hole.addEllipse(QPointF(0, 0), 15, 15)
    return path.subtracted(hole)


def gear(gear_request):
    size = gear_request.size
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    with QPainter(pixmap) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(size / 2, size / 2)
        painter.scale(size / GEAR_UNITS, size / GEAR_UNITS)
        painter.fillPath(gear_path(), QColor(gear_request.color))
    return pixmap


def stars(count, theme, *, size=14):
    filled = f'<span style="color:{theme.late}">{"★" * count}</span>'
    empty = f'<span style="color:{theme.line}">{"★" * (3 - count)}</span>'
    widget = label()
    widget.setTextFormat(Qt.TextFormat.RichText)

    def apply():
        widget.setText(f'<span style="font-size:{scaled(size)}px">{filled}{empty}</span>')

    return on_scale(widget, apply)


def clock_text(seconds):
    minutes, rest = divmod(int(seconds), 60)
    return f"{minutes}:{rest:02}"


def duration_text(seconds):
    hours, rest = divmod(int(seconds) // 60, 60)
    return f"{hours} h {rest} min" if hours else f"{rest} min"


def offset_text(seconds):
    milliseconds = round(seconds * 1000)
    if not milliseconds:
        return "on the beat"
    return f"{milliseconds:+} ms {'late' if milliseconds > 0 else 'early'}"
