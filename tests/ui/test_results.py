from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from tests.support.play import chart_view, scripted_run, shows


def test_every_number_is_on_the_results_and_a_bar_click_loops_it(harness):
    scripted_run(harness, "beat01", offset=0.06)
    harness.screen().actions["enter"]()
    for text in [
        "50%",
        "Longest streak",
        "0 notes",
        "+60 ms late",
        "No earlier whole run",
        "On time",
        "Early",
        "Late",
        "Too soft",
        "Too loud",
        "Missed",
        "Extra",
        "TIMING SPREAD",
        "BY DRUM",
        "Hi-hat",
        "Kick",
        "Snare",
        "BAR BY BAR",
        "YOUR LAST 10 RUNS",
        "WHAT NEXT",
    ]:
        assert shows(harness, text), text
    widgets = harness.screen().widget.findChildren(QWidget)
    grid = next(w for w in widgets if hasattr(w, "bar_point"))
    grid.grab()
    QTest.mouseClick(
        grid,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        grid.bar_point(2).toPoint(),
    )
    assert shows(harness, "Bars 3 – 3")
    assert chart_view(harness).bar_point(2) is not None


def test_enter_takes_the_first_suggestion(harness):
    scripted_run(harness, "beat01", offset=None)
    harness.screen().actions["enter"]()
    harness.screen().actions["enter"]()
    assert shows(harness, "Bars 1 – 7")
