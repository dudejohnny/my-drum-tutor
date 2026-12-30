from dataclasses import make_dataclass
from functools import partial

from src.ui.chart_fixes import FixPanelSetup, fix_list
from src.ui.chart_preview import ChartPreviewSetup, make_chart_preview
from src.ui.scale import fixed_width
from src.ui.song_form import (
    FormSetup,
    drums_card,
    mapping_card,
    thresholds_card,
)
from src.ui.widgets import box, button, card, clear, column, label, row, scroll

WorkbenchSetup = make_dataclass(
    "WorkbenchSetup",
    ["theme", "title", "actions", "left_cards", "on_change", "on_listen"],
    frozen=True,
    slots=True,
    kw_only=True,
)
WorkbenchView = make_dataclass(
    "WorkbenchView",
    [
        "subtitle",
        "details",
        "source",
        "thresholds",
        "chart_data",
        "drum_rows",
        "unmapped_rows",
        "check_rows",
        "fix_rows",
        "level_counts",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
CheckRow = make_dataclass("CheckRow", ["text", "bar_index", "fixes"], frozen=True, slots=True)
Workbench = make_dataclass(
    "Workbench", ["widget", "show", "refresh", "preview"], frozen=True, slots=True
)

LEFT_WIDTH = 380
RIGHT_WIDTH = 340


def checks_card(check_rows, *, on_show, on_fix):
    rows = []
    for check_row in check_rows:
        buttons = []
        if check_row.bar_index is not None:
            buttons.append(button("Show", partial(on_show, check_row.bar_index), role="link"))
        buttons += [button("Fix", partial(on_fix, fix), role="link") for fix in check_row.fixes]
        rows.append(row(label(check_row.text, wrap=True), *buttons))
    if not rows:
        rows = [label("Nothing looks wrong.", role="small")]
    return card(
        label("Things to check", role="heading"),
        label("Suggestions only. You decide each one.", role="small"),
        *rows,
    )


def make_workbench(workbench_setup):
    theme, on_change = workbench_setup.theme, workbench_setup.on_change
    preview = make_chart_preview(ChartPreviewSetup(theme, workbench_setup.on_listen))
    form_setup = FormSetup(theme, on_change)
    left_layout = column(spacing=10)
    right_layout = column(spacing=10)
    subtitle = label(role="dim")
    thresholds = None

    def panel(layout, width):
        area = scroll(box(layout))
        fixed_width(area, width)
        return area

    top = box(
        row(
            label(workbench_setup.title, role="title"),
            subtitle,
            None,
            *workbench_setup.actions,
            spacing=14,
            margins=14,
        ),
        role="header",
    )
    body = row(
        panel(left_layout, LEFT_WIDTH),
        preview.widget,
        panel(right_layout, RIGHT_WIDTH),
        spacing=14,
        margins=14,
    )
    widget = box(column(top, body, spacing=0))

    def refresh(workbench_view):
        clear(right_layout)
        preview.show(workbench_view.chart_data)
        thresholds.show_counts(workbench_view.level_counts)

        def fixed(fix):
            on_change("fix", fix)

        right = [
            drums_card(workbench_view.drum_rows),
            mapping_card(form_setup, workbench_view.unmapped_rows),
            checks_card(workbench_view.check_rows, on_show=preview.goto, on_fix=fixed),
        ]
        if workbench_view.fix_rows:
            panel_setup = FixPanelSetup(
                partial(on_change, "undo"), partial(on_change, "undo_all", None)
            )
            right.append(fix_list(panel_setup, workbench_view.fix_rows))
        for item in right:
            right_layout.addWidget(item)
        right_layout.addStretch()

    def show(workbench_view):
        nonlocal thresholds
        subtitle.setText(workbench_view.subtitle)
        thresholds = thresholds_card(form_setup, workbench_view.thresholds)
        clear(left_layout)
        for item in workbench_setup.left_cards(form_setup, workbench_view, thresholds.widget):
            left_layout.addWidget(item)
        left_layout.addStretch()
        refresh(workbench_view)

    return Workbench(widget, show, refresh, preview)
