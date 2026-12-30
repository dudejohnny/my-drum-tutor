from src.ui.scale import fixed_width
from src.ui.widgets import label, row


def field_row(title, *items):
    name = label(title, role="dim")
    fixed_width(name, 160)
    return row(name, *items, None, spacing=10)
