import json
import shutil
from dataclasses import make_dataclass, replace
from pathlib import Path
from tempfile import mkdtemp
from uuid import uuid4

from src.chart.derive import derive
from src.chart.midi_reader import read_midi
from src.chart.model import Fix, Part, ReadRequest, Recipe, Section, Thresholds
from src.chart.timing import seconds_at
from src.judging.score import stars_of
from src.outcome import Outcome
from src.stats.bests import best_score
from src.store.codec import FileWrite, decode, encode, write_atomic
from src.store.model import (
    LoadedSong,
    SongDetails,
    SongList,
    SongPreference,
    SongRow,
)

DETAILS = "song.json"
CHART = "chart.mid"
AUDIO_TYPES = [".mp3", ".wav", ".flac", ".m4a", ".ogg"]
BROKEN = (OSError, ValueError, KeyError, TypeError, AttributeError)

SongRef = make_dataclass("SongRef", ["library", "id"], frozen=True, slots=True)
RowInput = make_dataclass(
    "RowInput",
    ["details_list", "run_records", "preferences", "strictness"],
    frozen=True,
    slots=True,
)


def songs_folder(library):
    return library / "songs"


def folder_of(song_ref):
    return songs_folder(song_ref.library) / song_ref.id


def new_id():
    return uuid4().hex


def recipe_from(doc):
    return Recipe(
        {int(pitch): drum for pitch, drum in doc["mapping"].items()},
        decode(Thresholds, doc["thresholds"]),
        [decode(Section, s) for s in doc["sections"]],
        [decode(Fix, f) for f in doc["fixes"]],
    )


def details_from(doc):
    details = decode(SongDetails, doc)
    return replace(
        details,
        recipe=recipe_from(details.recipe),
        part=decode(Part, details.part) if details.part else None,
    )


def read_details(folder):
    return details_from(json.loads((folder / DETAILS).read_text("utf-8")))


def details_bytes(details):
    return json.dumps(encode(details), indent=2).encode()


def list_songs(library):
    found, problems = [], []
    folder = songs_folder(library)
    for path in sorted(folder.iterdir()) if folder.exists() else []:
        if path.name.startswith(".") or not path.is_dir():
            continue
        try:
            found.append(read_details(path))
        except BROKEN:
            problems.append(f"The song in {path} cannot be read.")
    return SongList(found, problems)


def describe(details, source, chart):
    last = chart.bars[-1]
    return replace(
        details,
        part=source.part,
        bpm=source.bpm,
        bar_count=len(chart.bars),
        seconds=seconds_at(last.start + last.length, source.bpm),
        meter=f"{chart.bars[0].numerator}/{chart.bars[0].denominator}",
    )


def audio_path(folder, details):
    if details.backing_kind == "audio" and details.audio_name:
        return folder / Path(details.audio_name).name
    return None


def load_song(song_ref):
    folder = folder_of(song_ref)
    try:
        details = read_details(folder)
        data = (folder / CHART).read_bytes()
    except BROKEN:
        return Outcome(None, "This song cannot be read. Remove it or import it again.")
    outcome = read_midi(ReadRequest(data, details.part))
    if outcome.problem:
        return Outcome(None, outcome.problem)
    chart = derive(outcome.value, details.recipe)
    return Outcome(LoadedSong(details, outcome.value, chart, audio_path(folder, details)))


def save_details(library, details):
    folder = folder_of(SongRef(library, details.id))
    write_atomic(FileWrite(folder / DETAILS, details_bytes(details)))


def audio_name_of(path):
    return f"audio{path.suffix.lower()}"


def add_song(library, new_song):
    details = new_song.details
    folder = songs_folder(library)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        staging = Path(mkdtemp(prefix=".tmp-", dir=folder))
        try:
            if new_song.audio_source:
                name = audio_name_of(new_song.audio_source)
                shutil.copyfile(new_song.audio_source, staging / name)
                details = replace(details, backing_kind="audio", audio_name=name)
            (staging / CHART).write_bytes(new_song.data)
            write_atomic(FileWrite(staging / DETAILS, details_bytes(details)))
            staging.rename(folder / details.id)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
    except OSError:
        return Outcome(None, "The song could not be saved. Check the free space and try again.")
    return Outcome(details)


def attach_audio(library, new_song):
    details = new_song.details
    folder = folder_of(SongRef(library, details.id))
    name = audio_name_of(new_song.audio_source)
    try:
        shutil.copyfile(new_song.audio_source, folder / f".tmp-{name}")
        (folder / f".tmp-{name}").replace(folder / name)
    except OSError:
        return Outcome(None, "The audio file could not be copied.")
    changed = replace(details, backing_kind="audio", audio_name=name, audio_offset=0.0)
    save_details(library, changed)
    return Outcome(changed)


def chart_bytes(song_ref):
    return (folder_of(song_ref) / CHART).read_bytes()


def remove_song(database, song_ref):
    with database:
        database.execute("DELETE FROM runs WHERE song_id = ?", (song_ref.id,))
        database.execute("DELETE FROM song_preferences WHERE song_id = ?", (song_ref.id,))
    shutil.rmtree(folder_of(song_ref))


def sweep(library):
    for path in songs_folder(library).glob(".tmp-*"):
        shutil.rmtree(path, ignore_errors=True)


def song_rows(row_input):
    by_song = {}
    for run in row_input.run_records:
        by_song.setdefault(run.song_id, []).append(run)
    for details in row_input.details_list:
        found = by_song.get(details.id, [])
        best = best_score(found, row_input.strictness)
        preference = row_input.preferences.get(details.id, SongPreference(details.id))
        yield SongRow(
            id=details.id,
            title=details.title,
            artist=details.artist,
            difficulty=details.difficulty,
            bpm=details.bpm,
            seconds=details.seconds,
            backing_kind=details.backing_kind,
            best=best,
            stars=stars_of(best) if best is not None else 0,
            last_played=max((run.started_at for run in found), default=None),
            favourite=preference.favourite,
            built_in=details.built_in,
            tags=details.tags,
        )
