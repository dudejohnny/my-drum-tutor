from dataclasses import make_dataclass, replace

from src.chart.model import bar_end
from src.chart.timing import bar_at
from src.ui.chart_view import ChartMarks, ChartViewSetup, make_chart_view
from src.ui.widgets import button, card, label, row

ChartPreview = make_dataclass(
    "ChartPreview", ["widget", "show", "goto", "playhead"], frozen=True, slots=True
)
ChartPreviewSetup = make_dataclass(
    "ChartPreviewSetup", ["theme", "on_listen"], frozen=True, slots=True
)

PAGE_BARS = 8


def make_chart_preview(preview_setup):
    chart_data = None
    page = 0
    selected = None
    playing_at = None
    view = make_chart_view(ChartViewSetup(preview_setup.theme, lambda bar: None))
    range_label = label(role="small")
    page_label = label(role="small")
    listen = button("Listen", preview_setup.on_listen)

    def pages():
        return max(1, (len(chart_data.chart.bars) - 1) // PAGE_BARS + 1)

    def render():
        chart = chart_data.chart
        bars = chart.bars[page * PAGE_BARS : (page + 1) * PAGE_BARS]
        low, high = bars[0].start, bar_end(bars[-1])
        notes = [note for note in chart.notes if low <= note.tick < high]
        shown = replace(chart, bars=bars, notes=notes)
        view.show(replace(chart_data, chart=shown, bars_per_line=2))
        first, last = bars[0].index + 1, bars[-1].index + 1
        range_label.setText(f"bars {first}–{last} of {len(chart.bars)}")
        page_label.setText(f"page {page + 1} of {pages()}")
        mark()

    def mark():
        inside = None
        if playing_at is not None:
            bars = chart_data.chart.bars[page * PAGE_BARS : (page + 1) * PAGE_BARS]
            if bars[0].start <= playing_at < bar_end(bars[-1]):
                inside = playing_at
        outlined = None if selected is None else range(selected, selected + 1)
        view.mark(ChartMarks(playhead=inside, outlined=outlined))

    def turn(step):
        nonlocal page
        page = min(max(page + step, 0), pages() - 1)
        render()

    def show(new_chart_data):
        nonlocal chart_data, page
        chart_data = new_chart_data
        page = min(page, pages() - 1)
        render()

    def goto(bar_index):
        nonlocal page, selected
        selected = bar_index
        page = bar_index // PAGE_BARS
        render()

    def playhead(tick):
        nonlocal playing_at, page
        playing_at = tick
        listen.setText("Listen" if tick is None else "Stop")
        if tick is not None:
            wanted = bar_at(chart_data.chart.bars, int(tick)).index // PAGE_BARS
            if wanted != page:
                page = wanted
                render()
                return
        mark()

    widget = card(
        row(label("Chart preview", role="heading"), None, range_label),
        view.widget,
        label(
            "Nothing is changed in the chart unless you choose a fix.", role="small", wrap=True
        ),
        row(
            listen,
            None,
            button("‹", lambda: turn(-1), tip="Previous page"),
            page_label,
            button("›", lambda: turn(1), tip="Next page"),
        ),
    )
    return ChartPreview(widget, show, goto, playhead)
