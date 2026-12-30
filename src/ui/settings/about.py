from src.ui.widgets import box, card, column, label


def about_panel(about_lines):
    title, *rest = about_lines
    return box(
        column(
            card(
                label(title, role="heading"),
                *(label(text, wrap=True) for text in rest),
            ),
            None,
        )
    )
