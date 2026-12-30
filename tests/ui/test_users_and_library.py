import pytest

from src.context import Route
from src.pages.settings import library as library_page
from src.pages.settings import users as users_page
from src.store import history, users
from src.store.model import RunQuery
from tests.support.play import shows
from tests.support.records import add_runs


def names(harness):
    return [user.name for user in users.list_users(harness.context.profile.database)]


@pytest.fixture
def answers(monkeypatch):
    given = {"text": "Maya", "path": None}
    monkeypatch.setattr(users_page, "ask_text", lambda request: given["text"])
    monkeypatch.setattr(users_page, "confirm", lambda request: True)
    monkeypatch.setattr(library_page, "confirm", lambda request: True)
    monkeypatch.setattr(library_page, "inform", lambda request: None)
    monkeypatch.setattr(library_page, "ask_save_path", lambda request: given["path"])
    monkeypatch.setattr(library_page, "ask_open_path", lambda request: given["path"])
    return given


def test_add_switch_and_remove_a_user_with_their_history(harness, answers):
    profile = harness.context.profile
    add_runs(harness.context, "beat01", [70.0])
    first = profile.user()
    harness.context.go(Route("settings", "users"))
    harness.press("+ Add user")
    assert names(harness) == ["Player 1", "Maya"]
    harness.press("Switch to")
    assert profile.user().name == "Maya"
    add_runs(harness.context, "beat01", [90.0])
    harness.press("Switch to")
    assert profile.user() == first
    harness.press("Remove…")
    assert names(harness) == ["Player 1"]
    assert [run.score for run in history.runs(profile.database, RunQuery())] == [70.0]


def test_rename_and_colour(harness, answers):
    harness.context.go(Route("settings", "users"))
    color = harness.context.profile.user().color
    harness.press("Rename")
    assert harness.context.profile.user().name == "Maya"
    harness.press("Colour")
    assert harness.context.profile.user().color != color


def test_back_up_then_restore_into_a_new_folder(harness, answers, tmp_path):
    add_runs(harness.context, "beat01", [70.0])
    answers["path"] = tmp_path / "all.drumbackup"
    harness.context.go(Route("settings", "library"))
    assert shows(harness, str(harness.context.places.library))
    harness.press("Back up…")
    assert answers["path"].stat().st_size > 10_000
    pointer = harness.context.places.pointer
    harness.press("Restore…")
    restored = pointer.read_text("utf-8")
    assert str(harness.context.places.library) + " " in restored
    assert not harness.context.shell.window.isVisible()
