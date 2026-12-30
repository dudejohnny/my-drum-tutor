import sys

from src.inputs.mapping import SHORTCUTS, Shortcut
from src.pages.settings.page import SettingsPage
from src.ui.settings.shortcuts import shortcuts_table
from src.ui.widgets import Screen


def keys_text(keys):
    if sys.platform != "darwin":
        return keys
    return keys.replace("Ctrl+", "Cmd+")


def open_page(context, reload):
    rows = [
        Shortcut(shortcut.action, keys_text(shortcut.keys), shortcut.label)
        for shortcut in SHORTCUTS
    ]
    return SettingsPage(
        Screen(shortcuts_table(rows)),
        "Fixed in this version. They never clash with the drum keys.",
    )
