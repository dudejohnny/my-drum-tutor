import pytest

from src.chart.derive import default_recipe, derive
from src.chart.model import BarRange
from src.content.build import PIECES, source_of
from src.plugs import PLUGS
from src.ui.chart_view import (
    ChartData,
    ChartMarks,
    ChartViewSetup,
    ExtraMark,
    first_row_for,
    make_chart_view,
    rows_visible,
)
from src.ui.scale import Scale, set_scale
from src.ui.theme import DARK
from tests.support.songs import quarter_song

UNSCALED = Scale(1.0, 1.0)


def chart_data(chart, style="full", **options):
    values = {"bars_per_line": 4, "notation_scale": 100, "show_sticking": True} | options
    return ChartData(chart=chart, line_shapes=PLUGS.notations[style], style=style, **values)


def shown(data, *, scale=UNSCALED, **setup):
    set_scale(scale)
    view = make_chart_view(ChartViewSetup(DARK, setup.pop("on_bar", print), **setup))
    view.widget.resize(1200, 600)
    view.show(data)
    view.widget.grab()
    return view


@pytest.mark.parametrize("style", ["full", "heads"])
@pytest.mark.parametrize("per_line", [1, 4, 8])
def test_every_visible_note_has_a_head_inside_the_widget(qt_application, style, per_line):
    chart = quarter_song(bars=8).chart
    view = shown(chart_data(chart, style, bars_per_line=per_line))
    first_line = [n for n in chart.notes if n.tick < per_line * 3840]
    points = [view.note_point(note.id) for note in first_line]
    assert all(point and 0 < point.x() < 1200 and 0 < point.y() < 600 for point in points)
    assert points == sorted(points, key=lambda point: point.x())


def test_a_line_is_repainted_only_when_its_grades_change(qt_application):
    chart = quarter_song(bars=8).chart
    view = shown(chart_data(chart))
    drawn = view.renders()
    view.mark(ChartMarks(playhead=100))
    view.widget.grab()
    assert view.renders() == drawn
    view.mark(ChartMarks(playhead=200, states={chart.notes[0].id: "on_time"}))
    view.widget.grab()
    assert view.renders() == drawn + 1
    view.mark(ChartMarks(playhead=300, states={chart.notes[0].id: "on_time"}))
    view.widget.grab()
    assert view.renders() == drawn + 1
    view.mark(ChartMarks(playhead=300, extras=[ExtraMark(16000, "snare")]))
    view.widget.grab()
    assert view.renders() == drawn + 3


def test_the_current_line_sits_in_the_middle_except_at_the_ends():
    assert rows_visible(600, 140) == 4 and rows_visible(50, 140) == 1
    assert [first_row_for(line, rows=3, count=8) for line in range(8)] == [
        0,
        0,
        1,
        2,
        3,
        4,
        5,
        5,
    ]


def test_clicks_report_the_bar_or_the_note(qt_application):
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtTest import QTest

    chart = quarter_song(bars=8).chart
    bars, notes = [], []
    view = shown(chart_data(chart), on_bar=bars.append, on_note=notes.append)
    for point in [view.bar_point(5), view.note_point(chart.notes[3].id)]:
        QTest.mouseClick(
            view.widget,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            QPointF(point).toPoint(),
        )
    assert bars == [5] and notes == [chart.notes[3].id]


def test_the_playhead_line_is_scrolled_into_the_middle(qt_application):
    chart = quarter_song(bars=40).chart
    view = shown(chart_data(chart))
    view.mark(
        ChartMarks(playhead=chart.bars[20].start, loop=BarRange(20, 21), loop_label="LOOP")
    )
    view.widget.grab()
    assert view.first_row() == 4
    assert view.bar_point(20) is not None and view.bar_point(0) is None


def test_every_starter_piece_draws_in_both_styles(qt_application):
    for piece in PIECES:
        source = source_of(piece)
        chart = derive(source, default_recipe(source))
        for style in ["full", "heads"]:
            assert shown(chart_data(chart, style)).renders() > 0


def test_the_notation_follows_the_window_scale(qt_application):
    chart = quarter_song(bars=40).chart
    heights = [
        shown(chart_data(chart), scale=Scale(1.0, window)).widget.minimumHeight()
        for window in (0.5, 1.0, 2.0)
    ]
    assert heights[0] * 4 == heights[1] * 2 == heights[2]
