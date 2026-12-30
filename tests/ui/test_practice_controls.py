import mido
import pytest
from PySide6.QtCore import QRectF, QTimer
from PySide6.QtWidgets import QApplication, QPushButton

from src.chart.model import BarRange
from src.context import PracticeRoute, Route
from src.inputs.model import Stroke
from src.pages import common
from src.store import users
from src.store.model import User
from tests.support.play import chart_view, scripted_run


def practise(harness, **options):
    harness.context.go(Route("practice", PracticeRoute("beat01", **options)))


def picture(harness):
    QApplication.processEvents()
    widget = chart_view(harness).widget
    return widget.grab(QRectF(widget.rect()).toRect()).toImage()


def test_a_wrong_hit_in_wait_mode_leaves_a_shadow_that_fades(harness):
    practise(harness, mode="wait", autoplay=True)
    harness.run(0.3)
    before = picture(harness)
    devices = harness.context.devices
    devices.strokes.append(Stroke("midi", "crash", 90, devices.engine.now()))
    harness.run(0.05)
    assert picture(harness) != before
    harness.run(1.5)
    assert picture(harness) == before


def test_metronome_song_drums_and_backing_are_switched_and_kept(harness):
    practise(harness)
    audio = harness.context.profile.audio()
    for name in ["metronome", "song_drums", "backing"]:
        harness.screen().actions[name]()
    changed = harness.context.profile.audio()
    assert changed.metronome_on != audio.metronome_on
    assert changed.song_drums_on != audio.song_drums_on
    assert changed.backing_on != audio.backing_on


def test_the_hits_of_a_run_are_saved_as_midi(harness, tmp_path, monkeypatch):
    target = tmp_path / "mine.mid"
    monkeypatch.setattr(common, "ask_save_path", lambda request: target)
    scripted_run(harness, "beat01", offset=0.0)
    harness.screen().actions["save_playing"]()
    hits = [m for m in mido.MidiFile(target) if m.type == "note_on" and m.velocity]
    assert len(hits) > 50


@pytest.mark.parametrize(
    "route", [Route("catalog"), Route("practice", PracticeRoute("beat01"))]
)
def test_the_user_is_shown_and_switched_in_one_menu(harness, route):
    profile = harness.context.profile
    users.add_user(profile.database, User(None, "Maya", users.COLORS[1]))
    harness.context.go(route)

    def choose():
        menu = QApplication.activePopupWidget()
        next(a for a in menu.actions() if "Maya" in a.text()).trigger()
        menu.close()

    widgets = harness.screen().widget.findChildren(QPushButton)
    shown = next(b for b in widgets if b.toolTip() == "Switch user")
    assert "Player 1" in shown.text() and not shown.icon().isNull()
    QTimer.singleShot(0, choose)
    shown.click()
    assert profile.user().name == "Maya"


def open_by_button(harness):
    buttons = harness.screen().widget.findChildren(QPushButton)
    found = next(b for b in buttons if b.accessibleName() == "Settings")
    assert not found.icon().isNull()
    found.click()


def open_by_shortcut(harness):
    harness.context.shell.perform("settings")


def leave_by_button(harness):
    harness.press("‹  Settings")


def leave_by_shortcut(harness):
    harness.context.shell.perform("back")


@pytest.mark.parametrize("enter", [open_by_button, open_by_shortcut])
@pytest.mark.parametrize("leave", [leave_by_button, leave_by_shortcut])
def test_settings_opened_from_a_song_return_to_it(harness, enter, leave):
    loop = BarRange(1, 2)
    practise(harness, mode="wait", loop=loop, bpm=70, autoplay=True)
    harness.run(0.1)
    enter(harness)
    harness.press("Display")
    leave(harness)
    route = harness.context.route()
    assert route.name == "practice"
    assert route.argument == PracticeRoute("beat01", mode="wait", loop=loop, bpm=70)
    harness.context.go(Route("catalog"))
    harness.context.shell.perform("settings")
    leave(harness)
    assert harness.context.route().name == "catalog"
