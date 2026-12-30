from dataclasses import replace

from src.pages.settings.page import SettingsPage
from src.store.model import Preferences
from src.ui.settings.display import DisplaySetup, make_display

SHOWN = [
    "theme",
    "interface_scale",
    "notation_style",
    "bars_per_line",
    "notation_scale",
    "show_sticking",
]


def open_page(context, reload):
    profile, window = context.profile, context.shell.window

    def preference(name, value):
        profile.save_preferences(replace(profile.preferences(), **{name: value}))
        context.refresh()

    def size(window_size):
        window.showNormal()
        window.resize(window_size.width, window_size.height)

    def reset():
        defaults = Preferences()
        values = {name: getattr(defaults, name) for name in SHOWN}
        profile.save_preferences(replace(profile.preferences(), **values))
        context.refresh()

    screen = make_display(
        DisplaySetup(context.theme(), preference, size, context.shell.toggle_full_screen)
    )
    screen.show(profile.preferences())
    return SettingsPage(screen, "How the app and the chart look.", reset)
