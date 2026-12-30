from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QComboBox, QLineEdit, QSlider

from src.context import PracticeRoute, Route
from src.store import songs
from tests.support.midi import COWBELL, demo_midi
from tests.support.play import chart_view, shows


def widgets(harness, kind):
    QApplication.processEvents()
    found = harness.screen().widget.findChildren(kind)
    return [widget for widget in found if widget.isVisible()]


def named(harness, kind, name):
    return next(w for w in widgets(harness, kind) if w.objectName() == name)


def library_songs(harness):
    return songs.list_songs(harness.context.places.library).songs


def stored(harness, title):
    details = next(s for s in library_songs(harness) if s.title == title)
    song_ref = songs.SongRef(harness.context.places.library, details.id)
    return songs.load_song(song_ref).value


def choose(harness, name, text):
    combo = named(harness, QComboBox, name)
    index = combo.findText(text)
    combo.setCurrentIndex(index)
    combo.activated.emit(index)


def drop(harness, tmp_path):
    path = tmp_path / "demo.mid"
    path.write_bytes(demo_midi())
    harness.context.go(Route("drop", [path]))


def test_drop_map_the_cowbell_and_add(harness, tmp_path):
    before = len(library_songs(harness))
    drop(harness, tmp_path)
    for text in ["Notes not on the kit", "Cowbell (56) ×4"]:
        assert shows(harness, text), text
    choose(harness, f"map {COWBELL}", "Ride bell")
    assert shows(harness, "Ride bell")
    named(harness, QSlider, "ghost_max").setValue(20)
    assert shows(harness, "0 ghost")
    artist = next(
        w for w in widgets(harness, QLineEdit) if w.placeholderText().startswith("Artist")
    )
    artist.setText("The Testers")
    artist.editingFinished.emit()
    harness.press("Add to catalog")
    loaded = stored(harness, "Demo Groove")
    assert len(library_songs(harness)) == before + 1
    assert loaded.details.artist == "The Testers"
    assert loaded.details.recipe.thresholds.ghost_max == 20
    assert sum(note.drum == "ride_bell" for note in loaded.chart.notes) == 4
    assert harness.context.route().name == "catalog"


def test_listen_plays_the_preview_and_cancel_adds_nothing(harness, tmp_path):
    before = len(library_songs(harness))
    drop(harness, tmp_path)
    harness.press("Listen")
    engine = harness.context.devices.engine
    harness.until(lambda: engine.segments and engine.segments[-1].rolling)
    harness.run(3.0)
    harness.press("Stop")
    harness.press("Cancel")
    assert len(library_songs(harness)) == before


def test_a_broken_file_is_refused_with_a_message(harness, tmp_path):
    path = tmp_path / "broken.mid"
    path.write_bytes(b"not midi at all")
    harness.context.go(Route("drop", [path]))
    assert harness.context.route().name == "catalog"


def click_note(harness, note):
    view = chart_view(harness)
    view.widget.grab()
    QTest.mouseClick(
        view.widget,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        view.note_point(note.id).toPoint(),
    )
    QApplication.processEvents()
    return QApplication.activePopupWidget()


def test_fix_a_note_in_practice_and_undo_it(harness, tmp_path):
    drop(harness, tmp_path)
    harness.press("Add to catalog")
    loaded = stored(harness, "Demo Groove")
    kick = next(note for note in loaded.chart.notes if note.drum == "kick")
    harness.context.go(Route("practice", PracticeRoute(loaded.details.id)))
    harness.press("Edit chart")
    menu = click_note(harness, kick)
    delete = next(a for a in menu.actions() if a.text() == "Delete note")
    delete.trigger()
    menu.close()
    assert kick not in stored(harness, "Demo Groove").chart.notes
    assert shows(harness, "Bar 1, Kick: deleted")
    harness.press("Undo")
    assert kick in stored(harness, "Demo Groove").chart.notes


def test_the_editor_saves_sections_and_details(harness, tmp_path):
    drop(harness, tmp_path)
    harness.press("Add to catalog")
    song_id = stored(harness, "Demo Groove").details.id
    harness.context.go(Route("editor", song_id))
    harness.press("Add section")
    names = [w for w in widgets(harness, QLineEdit) if w.placeholderText() == "Name"]
    names[-1].setText("Outro")
    names[-1].editingFinished.emit()
    harness.press("Done")
    sections = stored(harness, "Demo Groove").chart.sections
    assert [section.name for section in sections][-1] == "Outro"
    assert len(sections) == 2
