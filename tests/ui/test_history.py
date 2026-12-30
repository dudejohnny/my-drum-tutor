from datetime import date

from src.context import Route
from src.store import history
from src.store.model import RunQuery
from src.ui import dialogs
from tests.support.play import shows
from tests.support.records import add_runs


def runs(harness):
    profile = harness.context.profile
    return history.runs(profile.database, RunQuery(user_id=profile.user().id))


def seeded(harness):
    add_runs(harness.context, "beat01", [55.0, 72.0])
    add_runs(harness.context, "beat02", [64.0])


def choose_song(harness, title):
    from PySide6.QtWidgets import QComboBox

    combos = harness.screen().widget.findChildren(QComboBox)
    picker = [c for c in combos if c.findText("All songs") >= 0][-1]
    index = picker.findText(title)
    picker.setCurrentIndex(index)
    picker.activated.emit(index)


def test_filter_delete_and_clear(harness, monkeypatch):
    seeded(harness)
    monkeypatch.setattr(dialogs, "confirm", lambda request: True)
    monkeypatch.setattr("src.pages.history.confirm", lambda confirm_request: True)
    harness.context.go(Route("history"))
    assert shows(harness, "Backbeat Basics")
    harness.press("Today")
    assert shows(harness, "72%")
    assert not shows(harness, "55%")
    harness.press("All time")
    choose_song(harness, "First Steps")
    assert not shows(harness, "64%")
    harness.press("Delete")
    assert [run.score for run in runs(harness) if run.song_id == "beat01"] == [55.0]
    harness.press("Clear this song's history")
    assert [run.song_id for run in runs(harness)] == ["beat02"]


def test_statistics_show_time_calendar_weak_drums_and_loops(harness):
    seeded(harness)
    harness.context.go(Route("statistics"))
    for text in ["MINUTES PER DAY", f"{date.today():%B %Y}", "DRUMS YOU MISS MOST"]:
        assert shows(harness, text), text
    assert shows(harness, "First Steps")
    harness.press("◀")
    assert not shows(harness, f"{date.today():%B %Y}")
    harness.press("▶")
    harness.press("Loop ")
    assert harness.context.route().name == "practice"
