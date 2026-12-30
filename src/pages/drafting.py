from src.chart.checks import checks
from src.pages.chart_editing import (
    drum_rows,
    fix_rows,
    level_counts,
    unmapped_rows,
)
from src.pages.common import chart_data_for
from src.ui.workbench import CheckRow, WorkbenchView


def workbench_view(context, draft, subtitle):
    return WorkbenchView(
        subtitle=subtitle,
        details=draft.details,
        source=draft.source,
        thresholds=draft.details.recipe.thresholds,
        chart_data=chart_data_for(context, draft.chart),
        drum_rows=list(drum_rows(draft.chart)),
        unmapped_rows=list(unmapped_rows(draft)),
        check_rows=[
            CheckRow(c.text, c.bar_index, c.fixes) for c in checks(draft.source, draft.chart)
        ],
        fix_rows=list(fix_rows(draft)),
        level_counts=level_counts(draft.chart),
    )
