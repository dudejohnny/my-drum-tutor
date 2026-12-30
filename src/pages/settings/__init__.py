from src.context import Route
from src.pages.settings import input_mapping
from src.ui.settings.frame import FrameSetup, settings_frame
from src.ui.widgets import Screen

PAGES = {
    "input": input_mapping.open_page,
}
TITLES = {
    "input": "Input & mapping",
}


def open_page(context, name):
    name = name or "input"
    page = PAGES[name](context, lambda: context.go(Route("settings", name)))
    widget = settings_frame(
        FrameSetup(
            pages=list(TITLES.items()),
            current=name,
            title=TITLES[name],
            subtitle=page.subtitle,
            content=page.screen.widget,
            on_page=lambda chosen: context.go(Route("settings", chosen)),
            on_back=lambda: context.go(Route("catalog")),
            on_reset=page.reset,
        )
    )
    return Screen(
        widget,
        frame=page.screen.frame,
        actions=page.screen.actions,
        close=page.screen.close,
    )
