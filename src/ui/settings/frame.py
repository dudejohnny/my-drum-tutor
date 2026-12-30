from dataclasses import make_dataclass
from functools import partial

from src.ui.scale import fixed_width
from src.ui.widgets import box, button, column, label, row, scroll

FrameSetup = make_dataclass(
    "FrameSetup",
    ["pages", "current", "title", "subtitle", "content", "on_page", "on_back", "on_reset"],
    frozen=True,
    slots=True,
    kw_only=True,
)

PageLink = make_dataclass("PageLink", ["name", "title"], frozen=True, slots=True)

SIDE_WIDTH = 220


def settings_frame(frame_setup):
    links = []
    for page_link in frame_setup.pages:
        name, title = page_link.name, page_link.title
        link = button(
            title.replace("&", "&&"), partial(frame_setup.on_page, name), role="segment"
        )
        link.setCheckable(True)
        link.setChecked(name == frame_setup.current)
        link.setStyleSheet("text-align: left;")
        links.append(link)
    side = box(
        column(
            button("‹  Settings", frame_setup.on_back, role="flat"),
            12,
            *links,
            None,
            spacing=4,
            margins=12,
        ),
        role="sidebar",
    )
    fixed_width(side, SIDE_WIDTH)
    reset = []
    if frame_setup.on_reset:
        reset = [button("Reset to defaults", frame_setup.on_reset)]
    head = row(
        column(
            label(frame_setup.title, role="title"),
            label(frame_setup.subtitle, role="dim"),
            spacing=2,
        ),
        None,
        *reset,
    )
    body = column(head, scroll(frame_setup.content), spacing=14, margins=26)
    body.setStretch(1, 1)
    main = box(body)
    layout = row(side, main, spacing=0)
    layout.setStretch(1, 1)
    return box(layout)
