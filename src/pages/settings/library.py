from datetime import date

from src.pages.settings.page import SettingsPage
from src.store import archive
from src.ui.dialogs import (
    ConfirmRequest,
    PathRequest,
    ask_folder,
    ask_open_path,
    ask_save_path,
    confirm,
    inform,
)
from src.ui.settings.library import LibrarySetup, library_panel
from src.ui.widgets import Screen

PATTERN = "Backups (*.drumbackup)"


def open_page(context, reload):
    places, database = context.places, context.profile.database

    def restart(text):
        inform(ConfirmRequest(widget, "Open My Drum Tutor again", text, "Close now"))
        context.shell.window.close()

    def move():
        target = ask_folder(PathRequest(widget, "Choose an empty folder", "", ""))
        if not target:
            return
        outcome = archive.move_library(archive.MoveRequest(places, database, target))
        if outcome.problem:
            context.shell.toast(outcome.problem)
        else:
            restart(f"The library was copied to {outcome.value}. The old folder is kept.")

    def back_up():
        name = f"My Drum Tutor {date.today().isoformat()}.drumbackup"
        target = ask_save_path(PathRequest(widget, "Back up", PATTERN, name))
        if not target:
            return
        request = archive.BackupRequest(places.library, database, target)
        outcome = archive.back_up(request)
        context.shell.toast(outcome.problem or f"Backed up to {target.name}")

    def restore():
        path = ask_open_path(PathRequest(widget, "Restore", PATTERN, ""))
        if not path:
            return
        text = "The restored copy replaces what you see. Today's library stays on disk."
        if not confirm(ConfirmRequest(widget, "Restore this backup?", text, "Restore")):
            return
        outcome = archive.restore(archive.RestoreRequest(places, path))
        if outcome.problem:
            context.shell.toast(outcome.problem)
        else:
            restart(f"The backup was restored into {outcome.value}.")

    widget = library_panel(LibrarySetup(move, back_up, restore), places.library)
    return SettingsPage(Screen(widget), "Your songs, history and settings.")
