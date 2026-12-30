from dataclasses import replace
from itertools import groupby
from operator import attrgetter

import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QLabel

from src.chart.model import BarRange
from src.chart.timing import seconds_at
from src.content.build import PIECES, build
from src.context import PracticeRoute, Route
from src.inputs.model import Stroke
from src.store import history
from src.store.model import RunQuery
from tests.support.play import load_chart, shows

SETTINGS = ["input", "audio", "display", "users", "library", "shortcuts", "about"]


def rolling(harness):
    segments = harness.context.devices.engine.segments
    return bool(segments) and segments[-1].rolling


def saved_runs(harness):
    return history.runs(harness.context.profile.database, RunQuery())


def stroke(harness, drum, moment):
    harness.context.devices.strokes.append(Stroke("midi", drum, 80, moment))


def test_two_passes_of_a_loop_are_graded_and_not_saved(harness):
    chart = load_chart(harness, "beat01")
    loop = BarRange(1, 1)
    bar = chart.bars[1]
    notes = [n for n in chart.notes if bar.start <= n.tick < bar.start + bar.length]
    harness.context.go(Route("practice", PracticeRoute("beat01", loop=loop, autoplay=True)))
    harness.until(lambda: rolling(harness))
    engine = harness.context.devices.engine
    segment = engine.segments[-1]
    start = (segment.frame - segment.run_frame) / engine.rate()
    first, length = seconds_at(bar.start, chart.bpm), seconds_at(bar.length, chart.bpm)
    waiting = sorted(
        (start + first + p * length + seconds_at(n.tick - bar.start, chart.bpm), n.drum)
        for p in range(3)
        for n in notes
    )

    def done():
        while waiting and waiting[0][0] <= engine.now():
            moment, drum = waiting.pop(0)
            stroke(harness, drum, moment)
        return len(waiting) <= len(notes) // 2 and shows(harness, "best pass")

    harness.until(done, limit=60)
    assert shows(harness, "Last pass 100% · best pass 100%")
    assert saved_runs(harness) == []


def test_wait_mode_advances_on_the_right_drums_and_saves_nothing(harness):
    chart = load_chart(harness, "beat01")
    harness.context.go(Route("practice", PracticeRoute("beat01", mode="wait", autoplay=True)))
    chords = [list(notes) for _, notes in groupby(chart.notes, key=attrgetter("tick"))]
    engine = harness.context.devices.engine
    harness.run(0.3)
    assert not shows(harness, "not in the chart")
    reached = 0
    for chord in chords:
        harness.run(seconds_at(chord[0].tick - reached, chart.bpm) + 0.05)
        reached = chord[0].tick
        for note in chord:
            stroke(harness, note.drum, engine.now())
    harness.until(lambda: shows(harness, "WAIT MODE"), limit=30)
    assert saved_runs(harness) == []


def test_listen_mode_plays_to_the_end_and_saves_nothing(harness):
    harness.context.go(Route("practice", PracticeRoute("beat01", mode="listen", autoplay=True)))
    harness.until(lambda: rolling(harness))
    harness.until(lambda: not rolling(harness), limit=60)
    harness.run(0.2)
    assert shows(harness, "LISTEN")
    big = [w.text() for w in harness.screen().widget.findChildren(QLabel, "big")]
    assert "—" in big and "0%" not in big
    assert saved_runs(harness) == []


@pytest.mark.filterwarnings("ignore:Function. 'QDragEnterEvent:DeprecationWarning")
def test_a_file_dropped_on_the_window_opens_the_import_preview(harness, tmp_path):
    path = tmp_path / "dropped.mid"
    path.write_bytes(build(PIECES[0]).data)
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path))])
    event = QDropEvent(
        QPointF(10, 10),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    enter = QDragEnterEvent(
        QPointF(10, 10).toPoint(),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(harness.context.shell.window, enter)
    QApplication.sendEvent(harness.context.shell.window, event)
    assert harness.context.route().name == "drop"
    harness.press("Add to catalog")


def every_route(path):
    yield Route("catalog")
    yield Route("practice", PracticeRoute("beat01"))
    yield Route("trainer", PracticeRoute("beat01"))
    yield Route("drop", [path])
    yield Route("editor", "beat01")
    yield Route("free")
    yield Route("history")
    yield Route("statistics")
    for name in SETTINGS:
        yield Route("settings", name)


def test_every_screen_opens_and_draws_in_both_themes(harness, tmp_path):
    path = tmp_path / "song.mid"
    path.write_bytes(build(PIECES[0]).data)
    profile = harness.context.profile
    for theme in ["dark", "light"]:
        profile.save_preferences(replace(profile.preferences(), theme=theme))
        harness.context.refresh()
        for number, route in enumerate(every_route(path)):
            harness.context.go(route)
            harness.run(0.02)
            image = tmp_path / f"{theme}-{number}.png"
            harness.shot(image)
            assert image.stat().st_size > 5_000, route
            assert harness.context.route() == route
