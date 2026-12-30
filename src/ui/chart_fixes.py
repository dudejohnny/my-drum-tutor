from dataclasses import make_dataclass
from functools import partial

from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QMenu

from src.chart.drums import DRUMS
from src.chart.model import LEVELS, Fix
from src.ui.scale import on_scale, scaled
from src.ui.widgets import box, button, card, column, label, row, scroll

FixPanelSetup = make_dataclass(
    "FixPanelSetup", ["on_undo", "on_undo_all"], frozen=True, slots=True
)
NoteMenuRequest = make_dataclass(
    "NoteMenuRequest", ["parent", "note", "on_fix"], frozen=True, slots=True
)


def fix_list(fix_panel_setup, fix_rows):
    rows = [
        row(
            label(fix_row.text),
            None,
            button("Undo", partial(fix_panel_setup.on_undo, fix_row.fix), role="link"),
        )
        for fix_row in fix_rows
    ]
    if not rows:
        return card(
            label("CHART FIXES", role="caption"),
            label("No changes. Click a note in the chart to fix it.", role="small"),
        )
    body = box(column(*rows, spacing=4))
    area = scroll(body)
    on_scale(area, lambda: area.setMinimumHeight(scaled(90)))
    return card(
        row(
            label("CHART FIXES", role="caption"),
            None,
            button("Undo all", fix_panel_setup.on_undo_all, role="link"),
        ),
        area,
    )


def note_menu(note_menu_request):
    note, on_fix = note_menu_request.note, note_menu_request.on_fix
    menu = QMenu(note_menu_request.parent)

    def add(target, title, fix):
        target.addAction(title).triggered.connect(lambda checked=False: on_fix(fix))

    add(menu, "Delete note", Fix(note.id, "delete", None))
    drums = menu.addMenu("Change drum")
    for drum in DRUMS:
        if drum.name != note.drum:
            add(drums, drum.label, Fix(note.id, "drum", drum.name))
    levels = menu.addMenu("Level")
    for level in LEVELS:
        add(levels, level.title(), Fix(note.id, "level", level))
    sticking = menu.addMenu("Sticking")
    for title, hand in [("Right (R)", "R"), ("Left (L)", "L"), ("None", "")]:
        add(sticking, title, Fix(note.id, "sticking", hand))
    if note.ornament != "none":
        add(menu, f"Write as a plain note (not a {note.ornament})", Fix(note.id, "plain", None))
    menu.popup(QCursor.pos())
    return menu
