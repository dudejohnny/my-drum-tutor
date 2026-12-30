from functools import partial

from src.context import Route
from src.pages.settings import (
    about,
    audio,
    display,
    input_mapping,
    library,
    shortcuts,
    users,
)
from src.pages.settings.page import leave_settings
from src.ui.settings.frame import FrameSetup, PageLink, settings_frame
from src.ui.widgets import Screen

PAGES = {
    "input": input_mapping.open_page,
    "audio": audio.open_page,
    "display": display.open_page,
    "users": users.open_page,
    "library": library.open_page,
    "shortcuts": shortcuts.open_page,
    "about": about.open_page,
}
TITLES = {
    "input": "Input & mapping",
    "audio": "Audio output",
    "display": "Display",
    "users": "Users",
    "library": "Library & data",
    "shortcuts": "Shortcuts",
    "about": "About",
}


def open_page(context, name):
    name = name or "input"
    page = PAGES[name](context, lambda: context.go(Route("settings", name)))
    leave = partial(leave_settings, context)
    widget = settings_frame(
        FrameSetup(
            pages=[PageLink(key, title) for key, title in TITLES.items()],
            current=name,
            title=TITLES[name],
            subtitle=page.subtitle,
            content=page.screen.widget,
            on_page=lambda chosen: context.go(Route("settings", chosen)),
            on_back=leave,
            on_reset=page.reset,
        )
    )
    return Screen(
        widget,
        frame=page.screen.frame,
        actions={"back": leave} | (page.screen.actions or {}),
        close=page.screen.close,
    )
