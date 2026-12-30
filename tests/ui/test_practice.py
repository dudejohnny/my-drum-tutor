import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QLabel

from src.context import PracticeRoute, Route
from src.store import history
from src.store.model import RunQuery
from tests.support.play import chart_view, scripted_run


def rolling(harness):
    segments = harness.context.devices.engine.segments
    return bool(segments) and segments[-1].rolling


def texts(harness):
    widget = harness.screen().widget
    found = widget.findChildren(QLabel) + widget.findChildren(QAbstractButton)
    return " | ".join(item.text() for item in found if item.isVisible())


def runs(harness):
    profile = harness.context.profile
    return history.runs(profile.database, RunQuery(profile.user().id, "beat01"))


@pytest.mark.parametrize(
    ("offset", "score", "stars"), [(0.0, 100, 3), (0.06, 50, 0), (None, 0, 0)]
)
def test_scripted_players_through_the_real_window(harness, offset, score, stars):
    scripted_run(harness, "beat01", offset=offset)
    [run] = runs(harness)
    assert (run.score, run.summary.stars, run.whole) == (score, stars, True)
    assert f"{score}%" in texts(harness)
    assert ("New best at 80 BPM" in texts(harness)) == (score > 0)


def test_keys_pressed_in_the_window_reach_the_score(harness):
    harness.context.go(Route("practice", PracticeRoute("beat01", autoplay=True)))
    harness.until(lambda: rolling(harness))
    harness.run(3.2)
    QTest.keyClick(harness.screen().widget, Qt.Key.Key_F)
    harness.run(0.2)
    assert "Snare" in texts(harness)


def test_space_pauses_and_tempo_and_loop_change_only_then(harness):
    harness.context.go(Route("practice", PracticeRoute("beat01")))
    screen = harness.screen()
    screen.actions["play"]()
    harness.until(lambda: rolling(harness))
    harness.run(1.0)
    screen.actions["tempo_down_5"]()
    assert "100%" in texts(harness) and "94%" not in texts(harness)
    screen.actions["play"]()
    harness.run(0.1)
    assert "Paused" in texts(harness)
    screen.actions["tempo_down_5"]()
    assert "94%" in texts(harness)
    screen.actions["loop_select"]()
    for bar in (2, 1):
        click_bar(harness, bar)
    assert "Bars 2 – 3" in texts(harness)
    screen.actions["loop_clear"]()
    assert "Bars 2 – 3" not in texts(harness)
    click_bar(harness, 3)
    assert chart_view(harness).bar_point(3) is not None


def click_bar(harness, bar):
    view = chart_view(harness)
    view.widget.grab()
    QTest.mouseClick(
        view.widget,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        view.bar_point(bar).toPoint(),
    )
