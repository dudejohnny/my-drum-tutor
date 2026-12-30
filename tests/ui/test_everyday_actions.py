from dataclasses import replace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from src.audio import output_silent
from src.chart.model import BarRange
from src.context import PracticeRoute, Route
from src.inputs import midi_device
from src.inputs.model import InputPort, InputStatus, Press, Stroke
from src.outcome import Outcome
from src.pages import catalog
from src.pages.settings import library as library_page
from src.store import songs
from tests.support.app import open_harness
from tests.support.play import chart_view, shows
from tests.support.records import add_runs


def click_bar(harness, bar_index):
    QApplication.processEvents()
    view = chart_view(harness)
    QTest.mouseClick(
        view.widget,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        view.bar_point(bar_index).toPoint(),
    )


def song_ids(harness):
    return {song.id for song in songs.list_songs(harness.context.places.library).songs}


def test_two_clicks_on_the_chart_set_the_loop(harness):
    harness.context.go(Route("practice", PracticeRoute("beat01")))
    harness.screen().actions["loop_select"]()
    click_bar(harness, 3)
    click_bar(harness, 1)
    assert shows(harness, "Bars 2 – 4")
    harness.screen().actions["loop_clear"]()
    assert not shows(harness, "Bars 2 – 4")


def test_the_weakest_section_opens_as_a_loop(harness):
    add_runs(harness.context, "beat01", [70.0])
    harness.context.memory.selected_song = "beat01"
    harness.context.go(Route("catalog"))
    harness.press("Practice weakest section")
    route = harness.context.route()
    assert route.name == "practice"
    assert isinstance(route.argument.loop, BarRange)


def test_a_hit_lights_its_drum_for_a_moment(harness):
    harness.context.go(Route("practice", PracticeRoute("beat01")))
    devices = harness.context.devices

    def lit():
        found = harness.screen().widget.findChildren(QPushButton, "lit")
        return [chip.text().split("\n")[0] for chip in found]

    devices.strokes.append(Stroke("midi", "snare", 90, devices.engine.now()))
    harness.run(0.05)
    assert lit() == ["Snare"]
    harness.run(0.5)
    assert lit() == []


@pytest.mark.parametrize("answer", [False, True])
def test_a_song_is_removed_only_after_a_yes(harness, monkeypatch, answer):
    monkeypatch.setattr(catalog, "confirm", lambda request: answer)
    harness.context.memory.selected_song = "beat01"
    harness.context.go(Route("catalog"))
    harness.press("Remove")
    assert ("beat01" in song_ids(harness)) is not answer


def test_the_library_is_copied_and_the_old_one_kept(harness, monkeypatch, tmp_path):
    target = tmp_path / "moved"
    target.mkdir()
    monkeypatch.setattr(library_page, "ask_folder", lambda request: target)
    monkeypatch.setattr(library_page, "inform", lambda request: None)
    places = harness.context.places
    before = song_ids(harness)
    harness.context.go(Route("settings", "library"))
    harness.press("Move")
    assert str(target) in places.pointer.read_text("utf-8")
    assert {song.id for song in songs.list_songs(target).songs} == before
    assert song_ids(harness) == before


@pytest.mark.parametrize("sound", ["module", "app"])
def test_only_app_sound_is_heard_from_the_app(home, monkeypatch, sound):
    listeners, blocks = [], []
    open_stepped = output_silent.open_stepped

    def recorded(output_request, fill):
        return open_stepped(output_request, lambda request: blocks.append(fill(request)))

    def connect(input_request, on_press):
        listeners.append(on_press)
        status = InputStatus("Kit", True, None)
        return Outcome(InputPort(lambda: status, lambda: Outcome(None), lambda: None))

    monkeypatch.setattr(output_silent, "open_stepped", recorded)
    monkeypatch.setattr(midi_device, "connect", connect)
    harness = open_harness()
    profile, devices = harness.context.profile, harness.context.devices
    profile.save_input(replace(profile.input(), drum_sound_by_device={"Kit": sound}))
    listeners[-1](Press("midi", 38, 90, devices.engine.now()))
    assert [stroke.drum for stroke in devices.strokes] == ["snare"]
    harness.run(0.05)
    harness.close()
    assert any(block.any() for block in blocks) is (sound == "app")
