from src.ui.scale import fixed_width
from src.ui.widgets import box, card, column, label, row


def shortcuts_table(shortcut_rows):
    lines = []
    for shortcut_row in shortcut_rows:
        keys = label(shortcut_row.keys, role="badge")
        name = label(shortcut_row.label)
        fixed_width(name, 260)
        lines.append(row(name, keys, None))
    return box(column(card(*lines, spacing=6), None))
