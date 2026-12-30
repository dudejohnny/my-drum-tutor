import json
import sqlite3
import zipfile
from dataclasses import replace

import pytest

from src.audio.model import Buses
from src.chart import derive, midi_writer
from src.chart.model import Bar, Fix, RawNote, Section, Source, Thresholds
from src.inputs.presets import Preset
from src.judging.model import Grade, Hit, Target
from src.judging.score import Counts, Summary
from src.store import archive, database, history, settings, songs, users
from src.store.codec import decode
from src.store.model import (
    AudioSettings,
    CalibrationKey,
    FreeSession,
    InputSettings,
    NewSong,
    PracticeDay,
    Preferences,
    RunQuery,
    RunRecord,
    SongDetails,
    SongPreference,
    User,
    WindowPlace,
)
from src.store.paths import Places, places_from_environment, point_to


@pytest.fixture
def connection(tmp_path):
    opened = database.open_database(tmp_path / "library" / "tutor.db")
    users.ensure_user(opened)
    yield opened
    opened.close()


@pytest.fixture
def library(tmp_path):
    return tmp_path / "library"


def source():
    return Source(
        title="Test",
        bpm=100.0,
        bars=[Bar(0, 0, 3840, 4, 4)],
        raw_notes=[RawNote("0:56", 0, 56, 90), RawNote("960:38", 960, 38, 90)],
        backing_notes=[],
        sections=[Section("Song", 0, 0)],
        parts=[],
        part=None,
        stickings=[],
        warnings=[],
    )


def add_song(library, id="abc", **changes):
    recipe = derive.default_recipe(source())
    recipe = replace(
        recipe,
        mapping={56: "ride_bell"},
        thresholds=Thresholds(30, 100, False),
        fixes=[Fix("960:38", "level", "ghost")],
    )
    details = SongDetails(id=id, title="Test", recipe=recipe, **changes)
    data = midi_writer.write_song(source())
    return songs.add_song(library, NewSong(details, data, None)).value


def a_run(user, song_id="abc", score=88.0, started_at="2026-12-30T10:00:00"):
    target = Target("960:38", 0, 0.6, "snare", "normal", "none", 0.0)
    return RunRecord(
        id=None,
        user_id=user.id,
        song_id=song_id,
        started_at=started_at,
        bpm=100.0,
        song_bpm=100.0,
        first_bar=0,
        whole=True,
        strictness="standard",
        source="midi",
        device="kit",
        score=score,
        summary=Summary(score, 2, Counts(on_time=1), 0.01, 0.0, 1),
        grades=[Grade(target, "on_time", 0.01, 90)],
        hits=[Hit(0.61, "snare", 90, "normal", 12.0)],
    )


def test_a_song_round_trips_with_pitch_keys(library):
    add_song(library)
    loaded = songs.load_song(songs.SongRef(library, "abc")).value
    assert loaded.details.recipe.mapping == {56: "ride_bell"}
    assert loaded.details.recipe.thresholds == Thresholds(30, 100, False)
    assert [(n.drum, n.level) for n in loaded.chart.notes] == [
        ("ride_bell", "normal"),
        ("snare", "ghost"),
    ]
    assert songs.list_songs(library).songs == [loaded.details]


def test_an_interrupted_import_leaves_nothing(library, monkeypatch):
    def broken(path, target):
        raise OSError

    monkeypatch.setattr("src.store.songs.shutil.copyfile", broken)
    details = SongDetails(id="x", recipe=derive.default_recipe(source()))
    outcome = songs.add_song(library, NewSong(details, b"data", library / "a.mp3"))
    assert outcome.problem and list(songs.songs_folder(library).iterdir()) == []
    (songs.songs_folder(library) / ".tmp-left").mkdir()
    songs.sweep(library)
    assert list(songs.songs_folder(library).iterdir()) == []


def test_a_broken_folder_is_reported_and_kept(library):
    add_song(library)
    (songs.songs_folder(library) / "broken").mkdir()
    found = songs.list_songs(library)
    assert len(found.songs) == 1 and "broken" in found.problems[0]
    assert (songs.songs_folder(library) / "broken").exists()
    assert songs.load_song(songs.SongRef(library, "broken")).problem


def test_old_and_new_documents_still_load():
    assert decode(Preferences, {"theme": "light", "unknown": 1}).theme == "light"
    assert decode(Preferences, {}).bars_per_line == 4


def test_settings_round_trip(connection):
    preset = Preset("Mine", {36: "kick"}, False)
    inputs = InputSettings(source="midi", keys={"F": "snare"}, presets=[preset])
    settings.save_input(connection, inputs)
    assert settings.load_input(connection) == inputs
    audio = AudioSettings(output="Speakers", buses=Buses(0.1, 0.2, 0.3, 0.4))
    settings.save_audio(connection, audio)
    assert settings.load_audio(connection) == audio
    calibrations = {CalibrationKey("midi", "app", "Speakers|2"): 0.012}
    settings.save_calibrations(connection, calibrations)
    assert settings.load_calibrations(connection) == calibrations
    settings.save_kit_ranges(connection, {"kit": Thresholds(20, 90)})
    assert settings.load_kit_ranges(connection) == {"kit": Thresholds(20, 90)}
    settings.save_window(connection, WindowPlace(1, 2, 800, 600, True))
    assert settings.load_window(connection).full_screen
    assert settings.load_seeded(connection).version == 0


def test_users_preferences_and_the_last_user(connection):
    [first] = users.list_users(connection)
    assert first.name == "Player 1"
    second = users.add_user(connection, User(None, "Sam", "#fff"))
    users.save_preferences(connection, second, Preferences(theme="light"))
    assert users.load_preferences(connection, second).theme == "light"
    assert users.load_preferences(connection, first) == Preferences()
    users.touch_user(connection, second)
    assert users.last_user(connection) == second
    users.update_user(connection, replace(second, name="Sim"))
    assert users.last_user(connection).name == "Sim"
    users.save_song_preference(connection, first, SongPreference("abc", True, 90.0))
    assert users.song_preferences(connection, first)["abc"].favourite


def test_history_round_trips_and_cascades_with_the_user(connection):
    second = users.add_user(connection, User(None, "Sam", "#fff"))
    saved = history.add_run(connection, a_run(second))
    assert history.runs(connection, RunQuery(user_id=second.id)) == [saved]
    history.add_practice_time(connection, second, PracticeDay("2026-12-30", 30.0))
    history.add_practice_time(connection, second, PracticeDay("2026-12-30", 12.0))
    assert history.practice_days(connection, second) == [PracticeDay("2026-12-30", 42.0)]
    session = FreeSession(
        id=None,
        user_id=second.id,
        started_at="2026-12-30T11:00:00",
        bpm=90.0,
        meter="4/4",
        grid="eighths",
        seconds=60.0,
        hit_count=10,
        on_time_share=0.5,
        mean_offset=0.01,
    )
    stored = history.add_free_session(connection, session)
    assert history.free_sessions(connection, second) == [stored]
    users.remove_user(connection, second)
    assert history.runs(connection, RunQuery()) == []
    assert history.practice_days(connection, second) == []
    with pytest.raises(AssertionError):
        users.remove_user(connection, users.list_users(connection)[0])


def test_delete_clear_and_remove_song(connection, library):
    [user] = users.list_users(connection)
    add_song(library)
    first = history.add_run(connection, a_run(user))
    history.add_run(connection, a_run(user))
    history.add_run(connection, a_run(user, "other"))
    history.delete_run(connection, first)
    assert len(history.runs(connection, RunQuery(song_id="abc"))) == 1
    history.clear_song(connection, RunQuery(user_id=user.id, song_id="other"))
    assert history.runs(connection, RunQuery(song_id="other")) == []
    songs.remove_song(connection, songs.SongRef(library, "abc"))
    assert history.runs(connection, RunQuery()) == []
    assert songs.list_songs(library).songs == []


def test_song_rows_join_details_runs_and_favourites(library):
    details = add_song(library)
    user = User(1, "a", "#000")
    found = [a_run(user, score=60), a_run(user, score=96, started_at="2026-12-31T09:00:00")]
    preferences = {"abc": SongPreference("abc", True)}
    [row] = songs.song_rows(songs.RowInput([details], found, preferences, "standard"))
    assert (row.best, row.stars, row.favourite) == (96, 3, True)
    assert row.last_played == "2026-12-31T09:00:00"
    [fresh] = songs.song_rows(songs.RowInput([details], [], {}, "standard"))
    assert (fresh.best, fresh.stars, fresh.last_played) == (None, 0, None)


def test_a_second_migration_runs_once(tmp_path):
    path = tmp_path / "m.db"
    database.open_database(path).close()
    extra = [*database.MIGRATIONS, ["ALTER TABLE users ADD COLUMN extra TEXT"]]
    for _ in range(2):
        opened = database.open_database(path, migrations=extra)
        assert opened.execute("PRAGMA user_version").fetchone()[0] == 2
        opened.close()


def test_a_failing_migration_changes_nothing(tmp_path):
    path = tmp_path / "m.db"
    database.open_database(path).close()
    broken = [*database.MIGRATIONS, ["CREATE TABLE half(x)", "NOT SQL"]]
    with pytest.raises(sqlite3.OperationalError):
        database.open_database(path, migrations=broken)
    opened = database.open_database(path)
    assert not opened.execute("SELECT name FROM sqlite_master WHERE name='half'").fetchall()
    opened.close()


def test_export_and_import_a_song_with_its_audio(library, tmp_path):
    audio = tmp_path / "take.wav"
    audio.write_bytes(b"RIFF")
    details = add_song(library)
    details = songs.attach_audio(library, NewSong(details, b"", audio)).value
    target = tmp_path / "song.drumsong"
    assert not archive.export_song(
        archive.ExportRequest(songs.SongRef(library, "abc"), target)
    ).problem
    other = tmp_path / "other"
    imported = archive.import_song(archive.ImportRequest(other, target)).value
    assert imported.id == "abc" and imported.audio_name == "audio.wav"
    assert imported.recipe == details.recipe
    again = archive.import_song(archive.ImportRequest(other, target)).value
    assert again.id != "abc" and len(songs.list_songs(other).songs) == 2


def test_unknown_and_malicious_entries_are_never_written(library, tmp_path):
    add_song(library)
    good = songs.songs_folder(library) / "abc"
    doc = json.loads((good / "song.json").read_text())
    doc["id"] = "../../evil"
    target = tmp_path / "bad.drumsong"
    with zipfile.ZipFile(target, "w") as made:
        made.writestr("song.json", json.dumps(doc))
        made.write(good / "chart.mid", "chart.mid")
        made.writestr("../escape.txt", "x")
        made.writestr("run.sh", "x")
    other = tmp_path / "deep" / "other"
    imported = archive.import_song(archive.ImportRequest(other, target)).value
    assert imported.id.isalnum()
    assert not list(tmp_path.rglob("escape.txt")) and not list(tmp_path.rglob("run.sh"))
    assert not list(tmp_path.rglob("evil"))
    (tmp_path / "junk.drumsong").write_bytes(b"junk")
    broken = archive.import_song(archive.ImportRequest(other, tmp_path / "junk.drumsong"))
    assert broken.problem


def test_back_up_restore_and_move(tmp_path):
    places = Places(tmp_path / "library", tmp_path / "location.json")
    opened = database.open_database(places.library / "tutor.db")
    users.ensure_user(opened)
    add_song(places.library)
    history.add_run(opened, a_run(users.list_users(opened)[0]))
    target = tmp_path / "all.drumbackup"
    assert not archive.back_up(archive.BackupRequest(places.library, opened, target)).problem
    restored = archive.restore(archive.RestoreRequest(places, target)).value
    assert restored != places.library
    assert json.loads(places.pointer.read_text())["library"] == str(restored)
    assert len(songs.list_songs(restored).songs) == 1
    copy = database.open_database(restored / "tutor.db")
    assert len(history.runs(copy, RunQuery())) == 1
    copy.close()
    moved = archive.move_library(
        archive.MoveRequest(places, opened, tmp_path / "elsewhere")
    ).value
    assert len(songs.list_songs(moved).songs) == 1 and (moved / "tutor.db").exists()
    inside = places.library / "sub"
    assert archive.move_library(archive.MoveRequest(places, opened, inside)).problem
    (tmp_path / "junk").write_bytes(b"junk")
    before = places.pointer.read_text()
    assert archive.restore(archive.RestoreRequest(places, tmp_path / "junk")).problem
    assert places.pointer.read_text() == before
    opened.close()


def test_the_environment_variable_overrides_both_places(home):
    places = places_from_environment()
    assert places == Places(home / "library", home / "location.json")
    point_to(replace(places, library=home / "elsewhere"))
    assert places_from_environment().library == home / "elsewhere"
