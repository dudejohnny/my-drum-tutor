import wave

import numpy as np
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit

from src.audio.model import Shift
from src.context import Route
from src.session import player
from src.store import songs
from src.store.model import NewSong
from src.ui.scale import scaled
from tests.support.play import shows


def clicks_wav(path):
    rate = 48000
    samples = np.zeros((rate * 30, 2), np.int16)
    for second in range(2, 30):
        samples[second * rate : second * rate + 200] = 20000
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(samples.tobytes())


def offset_of(harness, song_id):
    song_ref = songs.SongRef(harness.context.places.library, song_id)
    return songs.load_song(song_ref).value.details.audio_offset


def open_aligned(harness, tmp_path):
    library = harness.context.places.library
    path = tmp_path / "recording.wav"
    clicks_wav(path)
    details = songs.load_song(songs.SongRef(library, "beat01")).value.details
    songs.attach_audio(library, NewSong(details, None, path))
    harness.context.go(Route("align", "beat01"))


def record_shifts(monkeypatch):
    shifts = []

    def shift(origin):
        shifts.append(origin)
        return Shift(origin)

    monkeypatch.setattr(player, "Shift", shift)
    return shifts


def test_nudge_and_typing_move_bar_one_and_are_heard_at_once(harness, tmp_path, monkeypatch):
    shifts = record_shifts(monkeypatch)
    open_aligned(harness, tmp_path)
    harness.press("+100 ms")
    harness.press("+10 ms")
    harness.press("-1 ms")
    assert offset_of(harness, "beat01") == 0.109
    field = harness.screen().widget.findChildren(QLineEdit)[0]
    field.setText("0:02.000")
    field.editingFinished.emit()
    assert offset_of(harness, "beat01") == 2.0
    engine = harness.context.devices.engine
    harness.press("▶ Play")
    harness.until(lambda: engine.segments and engine.segments[-1].rolling)
    harness.run(0.5)
    harness.press("+100 ms")
    harness.run(0.1)
    assert shifts == [round(2.1 * engine.rate())]
    harness.press("■ Stop")
    assert not shows(harness, "■")


def test_clicking_the_waveform_sets_bar_one(harness, tmp_path):
    open_aligned(harness, tmp_path)
    QApplication.processEvents()
    widgets = harness.screen().widget.findChildren(type(harness.screen().widget))
    overview = next(w for w in widgets if w.minimumHeight() == scaled(100))
    overview.grab()
    point = QPoint(overview.width() // 2, 20)
    QTest.mouseClick(overview, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
    assert abs(offset_of(harness, "beat01") - 15) < 0.1
