from dataclasses import replace
from datetime import date, timedelta

from src.pages.settings.page import SettingsPage
from src.store import history, users
from src.store.model import User
from src.ui.dialogs import ConfirmRequest, TextRequest, ask_text, confirm
from src.ui.settings.users import UserCard, UsersSetup, make_users
from src.ui.widgets import duration_text


def played_text(practice_days):
    if not practice_days:
        return "Not played yet"
    last = date.fromisoformat(max(day.day for day in practice_days))
    ago = (date.today() - last).days
    return {0: "Played today", 1: "Played yesterday"}.get(ago, f"Last played {last:%d %b}")


def open_page(context, reload):
    profile = context.profile
    database = profile.database

    def card_of(user):
        practice_days = history.practice_days(database, user)
        since = (date.today() - timedelta(days=6)).isoformat()
        week = sum(day.seconds for day in practice_days if day.day >= since)
        return UserCard(
            user,
            user.id == profile.user().id,
            played_text(practice_days),
            f"{duration_text(week)} this week",
            users.load_preferences(database, user).strictness.title(),
        )

    def show():
        screen.show([card_of(user) for user in users.list_users(database)])

    def switch(user):
        profile.switch_user(user)
        context.refresh()

    def ask_name(value):
        return ask_text(TextRequest(screen.widget, "User", "Name", value))

    def add():
        name = ask_name("")
        if name:
            count = len(users.list_users(database))
            color = users.COLORS[count % len(users.COLORS)]
            users.add_user(database, User(None, name, color))
            show()

    def changed(user):
        users.update_user(database, user)
        if user.id == profile.user().id:
            profile.switch_user(user)
            context.refresh()
        else:
            show()

    def rename(user):
        name = ask_name(user.name)
        if name:
            changed(replace(user, name=name))

    def colour(user):
        position = users.COLORS.index(user.color) if user.color in users.COLORS else -1
        changed(replace(user, color=users.COLORS[(position + 1) % len(users.COLORS)]))

    def remove(user):
        text = "Their history, practice time and favourites are deleted."
        if confirm(ConfirmRequest(screen.widget, f"Remove {user.name}?", text, "Remove")):
            users.remove_user(database, user)
            show()

    screen = make_users(UsersSetup(switch, add, rename, colour, remove))
    show()
    return SettingsPage(screen, "Everyone who plays here gets their own history.")
