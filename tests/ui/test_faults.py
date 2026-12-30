import pytest
import rtmidi2

from src.app import AppSetup, application, open_app
from src.audio import output_silent
from src.context import PracticeRoute, Route
from src.inputs import midi_device
from src.outcome import Outcome
from src.plugs import PLUGS
from src.store import songs
from src.store.model import NewSong
from src.store.paths import places_from_environment
from tests.support.play import shows, toast_text


def rolling(harness):
    segments = harness.context.devices.engine.segments
    return bool(segments) and segments[-1].rolling


def start_run(harness):
    harness.context.go(Route("practice", PracticeRoute("beat01", autoplay=True)))
    harness.until(lambda: rolling(harness))


def folder_of(harness, song_id):
    return songs.folder_of(songs.SongRef(harness.context.places.library, song_id))


@pytest.fixture
def plugged(monkeypatch):
    ports = ["Test kit"]

    class FakeIn:
        callback = None

        def open_port(self, index):
            pass

        def close_port(self):
            pass

    monkeypatch.setattr(rtmidi2, "MidiIn", FakeIn)
    monkeypatch.setattr(midi_device, "list_devices", lambda: list(ports))
    return ports


def test_a_dead_audio_output_pauses_the_run_and_is_reopened(harness):
    start_run(harness)
    opened = len(harness.ports)
    harness.ports[-1].stall(1.0)
    harness.app.tick(0.01)
    assert shows(harness, "audio output stopped")
    outcome = harness.context.devices.poll()
    assert "audio output stopped" in outcome.problem
    assert len(harness.ports) == opened + 1
    harness.run(0.2)
    assert not rolling(harness)
    harness.screen().actions["play"]()
    harness.until(lambda: rolling(harness))


def test_an_unplugged_kit_pauses_the_run_and_comes_back(harness, plugged):
    devices = harness.context.devices
    devices.poll()
    assert devices.midi_status().connected
    start_run(harness)
    plugged.clear()
    outcome = devices.poll()
    assert "disconnected" in outcome.problem
    harness.app.tick(0.01)
    assert shows(harness, "disconnected")
    harness.run(0.1)
    assert not rolling(harness)
    plugged.append("Test kit")
    assert devices.poll().problem is None
    assert devices.midi_status().connected


def test_damaged_song_files_are_explained(harness):
    (folder_of(harness, "beat01") / songs.DETAILS).write_text("{broken", "utf-8")
    harness.context.go(Route("catalog"))
    assert "cannot be read" in toast_text(harness)
    (folder_of(harness, "beat02") / songs.CHART).write_bytes(b"not midi")
    harness.context.go(Route("practice", PracticeRoute("beat02")))
    assert "MIDI" in toast_text(harness) or "cannot" in toast_text(harness)


def test_damaged_audio_plays_without_backing_and_says_so(harness, tmp_path):
    library = harness.context.places.library
    loaded = songs.load_song(songs.SongRef(library, "beat01")).value
    broken = tmp_path / "broken.wav"
    broken.write_bytes(b"not audio at all")
    songs.attach_audio(library, NewSong(loaded.details, b"", broken))
    start_run(harness)
    assert shows(harness, "audio")


def test_a_missing_output_is_tried_again_only_now_and_then(home, monkeypatch):
    tries = []

    def no_output(output_request, fill):
        tries.append(output_request)
        return Outcome(None, "No audio output was found.")

    places = places_from_environment()
    open_fallback = output_silent.open_output
    application()
    app = open_app(AppSetup(places, no_output, open_fallback, PLUGS))
    for _ in range(12):
        assert app.context.devices.poll()
    app.close()
    assert len(tries) == 3
