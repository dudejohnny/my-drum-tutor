from dataclasses import make_dataclass

from src.ui.widgets import box, button, card, column, label, row

LibrarySetup = make_dataclass(
    "LibrarySetup", ["on_move", "on_back_up", "on_restore"], frozen=True, slots=True
)


def library_panel(library_setup, folder):
    return box(
        column(
            card(
                label("Where your songs and history are", role="heading"),
                label(str(folder), role="bold", wrap=True),
                row(button("Move to another folder…", library_setup.on_move), None),
            ),
            card(
                label("Backup", role="heading"),
                label(
                    "One file with every song, the history of every user and the settings.",
                    role="small",
                ),
                row(
                    button("Back up…", library_setup.on_back_up),
                    button("Restore…", library_setup.on_restore),
                    None,
                ),
            ),
            None,
            spacing=12,
        )
    )
