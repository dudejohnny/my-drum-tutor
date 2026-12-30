from src.ui.widgets import Screen, box, column, label


def open_page(context, argument):
    return Screen(box(column(label("My Drum Tutor", role="title"), None, margins=24)))
