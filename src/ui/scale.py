from dataclasses import make_dataclass

from PySide6.QtCore import QObject, QSizeF
from PySide6.QtWidgets import QApplication, QHBoxLayout

WindowSize = make_dataclass("WindowSize", ["width", "height"], frozen=True, slots=True)
Scale = make_dataclass("Scale", ["interface", "window"], frozen=True, slots=True)
ScaleRequest = make_dataclass(
    "ScaleRequest", ["window_size", "interface_percent"], frozen=True, slots=True
)

REFERENCE = WindowSize(1920, 1280)
SMALLEST_INTERFACE = 8 / 13
INTERFACE, WINDOW = "interface_scale", "window_scale"


def window_scale(window_size):
    return min(window_size.width / REFERENCE.width, window_size.height / REFERENCE.height)


def scale_for(scale_request):
    window = window_scale(scale_request.window_size)
    interface = window * scale_request.interface_percent / 100
    return Scale(max(SMALLEST_INTERFACE, interface), window)


def current_scale():
    application = QApplication.instance()
    return Scale(application.property(INTERFACE) or 1.0, application.property(WINDOW) or 1.0)


def set_scale(scale):
    application = QApplication.instance()
    application.setProperty(INTERFACE, scale.interface)
    application.setProperty(WINDOW, scale.window)


def scaled(pixels):
    return round(pixels * current_scale().interface)


def canvas_of(widget):
    return QSizeF(widget.size()) / current_scale().interface


def on_scale(owner, apply):
    owner.rescalers = [*getattr(owner, "rescalers", []), apply]
    apply()
    return owner


def rescale(window):
    for owner in window.findChildren(QObject):
        for apply in getattr(owner, "rescalers", []):
            apply()


def fixed_width(widget, pixels):
    return on_scale(widget, lambda: widget.setFixedWidth(scaled(pixels)))


def add_gap(layout, pixels):
    layout.addSpacing(scaled(pixels))
    gap = layout.itemAt(layout.count() - 1).spacerItem()
    policy = gap.sizePolicy()
    across = isinstance(layout, QHBoxLayout)

    def apply():
        size = scaled(pixels)
        gap.changeSize(
            size if across else 0,
            0 if across else size,
            policy.horizontalPolicy(),
            policy.verticalPolicy(),
        )
        layout.invalidate()

    return on_scale(layout, apply)
