import sys
from dataclasses import make_dataclass

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

from src.context import Context, Memory, Route
from src.devices import DeviceSetup, open_devices
from src.pages import PAGES
from src.profile import open_profile
from src.startup import install_content, open_library
from src.store import settings
from src.store.model import WindowPlace
from src.ui.scale import ScaleRequest, WindowSize, current_scale, rescale, scale_for, set_scale
from src.ui.shell import ShellSetup, Tick, make_shell
from src.ui.theme import ThemeRequest, style_sheet, theme_named

AppSetup = make_dataclass(
    "AppSetup",
    ["places", "open_output", "open_fallback", "plugs"],
    frozen=True,
    slots=True,
)
App = make_dataclass("App", ["context", "tick", "close"], frozen=True, slots=True)

POLL_MILLISECONDS = 1000


def system_is_dark():
    return QApplication.styleHints().colorScheme() != Qt.ColorScheme.Light


def place_window(window, window_place):
    window.resize(window_place.width, window_place.height)
    if window_place.x is not None:
        screens = QApplication.screens()
        if any(s.availableGeometry().contains(window_place.x, window_place.y) for s in screens):
            window.move(window_place.x, window_place.y)
    if window_place.full_screen:
        window.showFullScreen()
    else:
        window.show()


def place_of(window):
    geometry = window.normalGeometry() if window.isFullScreen() else window.geometry()
    return WindowPlace(
        geometry.x(), geometry.y(), geometry.width(), geometry.height(), window.isFullScreen()
    )


def open_app(app_setup):
    places = app_setup.places
    database = open_library(places)
    problems = install_content(database, places.library)
    profile = open_profile(database)
    devices = open_devices(
        DeviceSetup(profile, app_setup.plugs, app_setup.open_output, app_setup.open_fallback)
    )
    route = Route("catalog")
    closed = False

    def theme():
        return theme_named(profile.preferences().theme, system_dark=system_is_dark())

    def wanted_scale():
        window_size = WindowSize(shell.window.width(), shell.window.height())
        return scale_for(ScaleRequest(window_size, profile.preferences().interface_scale))

    def on_resize():
        if wanted_scale() != current_scale():
            style()

    def style():
        scale = wanted_scale()
        set_scale(scale)
        request = ThemeRequest(theme(), 100 * scale.interface)
        QApplication.instance().setStyleSheet(style_sheet(request))
        rescale(shell.window)

    def go(target):
        nonlocal route
        route = target
        if target.name != "settings":
            context.memory.settings_return = None
        shell.show_screen(PAGES[target.name](context, target.argument))

    def refresh():
        style()
        go(route)

    def on_tick(elapsed):
        strokes = [devices.strokes.popleft() for _ in range(len(devices.strokes))]
        screen = shell.screen()
        if screen and screen.frame:
            screen.frame(Tick(strokes, elapsed))

    def on_drop(paths):
        go(Route("drop", paths))

    def on_close():
        nonlocal closed
        if closed:
            return
        closed = True
        screen = shell.screen()
        if screen and screen.close:
            screen.close()
        settings.save_window(database, place_of(shell.window))
        poll_timer.stop()
        devices.close()

    def on_action(action):
        if action == "back" and route.name != "catalog":
            go(Route("catalog"))
        elif action == "settings":
            go(Route("settings"))
        elif action.startswith("full_screen"):
            shell.toggle_full_screen()

    def poll():
        outcome = devices.poll()
        if outcome.problem:
            shell.toast(outcome.problem)

    shell = make_shell(ShellSetup(on_tick, on_drop, on_close, on_action, on_resize))
    context = Context(
        places=places,
        profile=profile,
        devices=devices,
        plugs=app_setup.plugs,
        shell=shell,
        theme=theme,
        go=go,
        route=lambda: route,
        refresh=refresh,
        memory=Memory(),
    )
    poll_timer = QTimer(shell.window)
    poll_timer.setInterval(POLL_MILLISECONDS)
    poll_timer.timeout.connect(poll)
    window_place = settings.load_window(database)
    shell.window.resize(window_place.width, window_place.height)
    style()
    place_window(shell.window, window_place)
    go(route)
    poll_timer.start()
    hints = QApplication.styleHints()
    hints.colorSchemeChanged.connect(
        lambda scheme: profile.preferences().theme == "system" and refresh()
    )
    for problem in [*problems, devices.engine.problem()]:
        if problem:
            shell.toast(problem)

    def close():
        shell.window.close()
        on_close()
        shell.window.deleteLater()

    return App(context, on_tick, close)


def application():
    existing = QApplication.instance()
    if existing:
        return existing
    sys.setswitchinterval(0.0005)
    created = QApplication(sys.argv[:1])
    created.setApplicationName("My Drum Tutor")
    created.setStyle("Fusion")
    created.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont))
    return created
