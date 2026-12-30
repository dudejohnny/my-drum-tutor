from src.ui.widgets import label, row


def field_row(title, *items):
    name = label(title, role="dim")
    name.setFixedWidth(160)
    return row(name, *items, None, spacing=10)
