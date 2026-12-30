from dataclasses import make_dataclass
from functools import partial

from PySide6.QtCore import Qt

from src.ui.scale import fixed_width, on_scale, scaled
from src.ui.widgets import (
    AvatarRequest,
    Screen,
    avatar,
    box,
    button,
    card,
    clear,
    column,
    label,
    primary,
    row,
    with_icon,
)

UsersSetup = make_dataclass(
    "UsersSetup",
    ["on_switch", "on_add", "on_rename", "on_colour", "on_remove"],
    frozen=True,
    slots=True,
)
UserCard = make_dataclass(
    "UserCard",
    ["user", "current", "played_text", "week_text", "strictness"],
    frozen=True,
    slots=True,
)

PERSONAL = [
    "History of runs and best scores",
    "Weak spots and suggestions",
    "Practice time and calendar",
    "Favourite songs",
    "Strictness and last tempo per song",
    "Interface scale, notation scale, bars per line, theme",
]
SHARED = [
    "The song catalog, with sections and chart fixes",
    "Kit mappings and presets",
    "Timing and dynamics calibration",
    "Audio devices and volumes",
]
CARDS_PER_ROW = 4


def centred(widget):
    widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return widget


def user_card(users_setup, user_view, *, removable):
    user = user_view.user
    picture = centred(label())
    on_scale(
        picture,
        lambda: picture.setPixmap(avatar(AvatarRequest(user.name, user.color, scaled(64)))),
    )
    actions = []
    if not user_view.current:
        actions.append(button("Switch to", partial(users_setup.on_switch, user), role="link"))
    actions.append(button("Rename", partial(users_setup.on_rename, user), role="link"))
    colour = button("Colour", partial(users_setup.on_colour, user), role="link")
    with_icon(colour, avatar, AvatarRequest(" ", user.color, 12), shown=12)
    actions.append(colour)
    if removable and not user_view.current:
        actions.append(button("Remove…", partial(users_setup.on_remove, user), role="link"))
    widget = card(
        picture,
        centred(label(user.name, role="heading")),
        centred(
            label("Playing now", role="badge")
            if user_view.current
            else label(user_view.played_text)
        ),
        centred(label(user_view.week_text, role="dim")),
        centred(label(f"Strictness: {user_view.strictness}", role="small")),
        row(None, *actions, None, spacing=4),
    )
    fixed_width(widget, 280)
    return widget


def listing(title, lines):
    return card(label(title, role="heading"), *(label(f"•  {line}") for line in lines), None)


def make_users(users_setup):
    layout = column(spacing=14)
    widget = box(layout)

    def show(user_cards):
        clear(layout)
        removable = len(user_cards) > 1
        cards = [user_card(users_setup, v, removable=removable) for v in user_cards]
        cards.append(card(None, primary("+ Add user", users_setup.on_add), None))
        fixed_width(cards[-1], 200)
        for start in range(0, len(cards), CARDS_PER_ROW):
            layout.addLayout(row(*cards[start : start + CARDS_PER_ROW], None, spacing=14))
        layout.addLayout(
            row(listing("Personal to each user", PERSONAL), listing("Shared", SHARED))
        )
        layout.addWidget(
            label(
                "The app opens as whoever played last. Removing a user deletes their "
                "history, after a confirmation.",
                role="small",
            )
        )
        layout.addStretch()

    return Screen(widget, show)
