from dataclasses import make_dataclass

from PySide6.QtCore import QPoint, QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMenu

from src.ui.widgets import (
    AvatarRequest,
    GearRequest,
    avatar,
    box,
    button,
    gear,
    keys_text,
    label,
    row,
)

HeaderSetup = make_dataclass(
    "HeaderSetup",
    ["theme", "title", "subtitle", "on_back", "on_switch", "on_settings"],
    frozen=True,
    slots=True,
)
UserView = make_dataclass("UserView", ["users", "current"], frozen=True, slots=True)
DeviceView = make_dataclass("DeviceView", ["name", "connected"], frozen=True, slots=True)
Header = make_dataclass(
    "Header",
    ["widget", "show_user", "show_device", "show_best", "show_subtitle"],
    frozen=True,
    slots=True,
)
UserButton = make_dataclass("UserButton", ["widget", "show"], frozen=True, slots=True)

GEAR_PIXELS = 22


def user_button(on_switch):
    widget = button("", role="chip", tip="Switch user")
    view = None

    def open_menu():
        menu = QMenu(widget)
        for user in view.users:
            mark = "●  " if user.id == view.current.id else "     "
            action = menu.addAction(mark + user.name)
            action.triggered.connect(lambda checked=False, found=user: on_switch(found))
        menu.exec(widget.mapToGlobal(QPoint(0, widget.height())))

    def show(user_view):
        nonlocal view
        view = user_view
        widget.setText(f"{view.current.name}  ▾")
        request = AvatarRequest(view.current.name, view.current.color, 18)
        widget.setIcon(QIcon(avatar(request)))

    widget.clicked.connect(lambda checked=False: open_menu())
    return UserButton(widget, show)


def make_header(header_setup):
    theme = header_setup.theme
    back = button("‹  Catalog", header_setup.on_back, role="flat")
    title = label(header_setup.title, role="heading")
    subtitle = label(header_setup.subtitle, role="dim")
    best = label("", role="pill")
    device = label("", role="pill")
    user = user_button(header_setup.on_switch)
    settings = button(
        "", header_setup.on_settings, role="icon", tip=keys_text("Settings (Ctrl+,)")
    )
    settings.setAccessibleName("Settings")
    settings.setIcon(QIcon(gear(GearRequest(theme.text, GEAR_PIXELS))))
    settings.setIconSize(QSize(GEAR_PIXELS, GEAR_PIXELS))
    widget = box(
        row(
            back, 16, title, 8, subtitle, None, best, user.widget, device, settings, margins=10
        ),
        role="header",
    )
    best.hide()

    def show_device(device_view):
        dot = theme.on_time if device_view.connected else theme.missed
        device.setText(f'<span style="color:{dot}">●</span>  {device_view.name}')

    def show_best(text):
        best.setText(text)
        best.setVisible(bool(text))

    return Header(widget, user.show, show_device, show_best, subtitle.setText)
