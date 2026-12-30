import shutil
import sqlite3
import zipfile
import zlib
from contextlib import closing
from dataclasses import make_dataclass, replace
from datetime import datetime
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory, mkdtemp

from src.outcome import Outcome
from src.store.codec import FileWrite, write_atomic
from src.store.model import NewSong
from src.store.paths import Places, point_to
from src.store.songs import (
    AUDIO_TYPES,
    CHART,
    DETAILS,
    SongRef,
    add_song,
    details_bytes,
    folder_of,
    new_id,
    read_details,
    songs_folder,
)

SIZE_LIMIT = 500 * 1024 * 1024
DATABASE = "tutor.db"
ARCHIVE_ERRORS = (
    OSError,
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
    RuntimeError,
    NotImplementedError,
    zipfile.BadZipFile,
    zlib.error,
    sqlite3.Error,
)

ExportRequest = make_dataclass("ExportRequest", ["song_ref", "target"], frozen=True, slots=True)
ImportRequest = make_dataclass("ImportRequest", ["library", "path"], frozen=True, slots=True)
BackupRequest = make_dataclass(
    "BackupRequest", ["library", "database", "target"], frozen=True, slots=True
)
RestoreRequest = make_dataclass("RestoreRequest", ["places", "path"], frozen=True, slots=True)
MoveRequest = make_dataclass(
    "MoveRequest", ["places", "database", "target"], frozen=True, slots=True
)


def song_files(folder):
    return [path for path in sorted(folder.iterdir()) if is_song_file(path.name)]


def is_song_file(name):
    audio = {f"audio{suffix}" for suffix in AUDIO_TYPES}
    return name in {DETAILS, CHART} | audio


def export_song(export_request):
    try:
        with zipfile.ZipFile(export_request.target, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in song_files(folder_of(export_request.song_ref)):
                archive.write(path, path.name)
    except ARCHIVE_ERRORS:
        return Outcome(None, "The song could not be exported. Choose another place.")
    return Outcome(export_request.target)


def checked_entries(archive, keep):
    entries = [entry for entry in archive.infolist() if keep(entry.filename)]
    if sum(entry.file_size for entry in entries) > SIZE_LIMIT:
        raise ValueError
    return entries


def extract(archive, entry, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(entry) as source, open(target, "wb") as out:
        shutil.copyfileobj(source, out)


def import_song(import_request):
    library = import_request.library
    broken = Outcome(None, "This is not a song file that can be imported.")
    try:
        with (
            zipfile.ZipFile(import_request.path) as archive,
            TemporaryDirectory() as staging,
        ):
            for entry in checked_entries(archive, is_song_file):
                extract(archive, entry, Path(staging, entry.filename))
            details = read_details(Path(staging))
            if not details.id.isalnum() or folder_of(SongRef(library, details.id)).exists():
                details = replace(details, id=new_id())
            audio = next((p for p in Path(staging).iterdir() if p.suffix in AUDIO_TYPES), None)
            data = Path(staging, CHART).read_bytes()
            write_atomic(FileWrite(Path(staging, DETAILS), details_bytes(details)))
            return add_song(library, NewSong(details, data, audio))
    except ARCHIVE_ERRORS:
        return broken


def copy_database(database, path):
    with closing(sqlite3.connect(path)) as target:
        database.backup(target)


def library_files(library):
    folder = songs_folder(library)
    for song in sorted(folder.iterdir()) if folder.exists() else []:
        if song.is_dir() and not song.name.startswith("."):
            yield from song_files(song)


def back_up(backup_request):
    library = backup_request.library
    try:
        with (
            TemporaryDirectory() as staging,
            zipfile.ZipFile(backup_request.target, "w", zipfile.ZIP_DEFLATED) as archive,
        ):
            copy = Path(staging, DATABASE)
            copy_database(backup_request.database, copy)
            archive.write(copy, DATABASE)
            for path in library_files(library):
                archive.write(path, path.relative_to(library).as_posix())
    except ARCHIVE_ERRORS:
        return Outcome(None, "The backup could not be written. Choose another place.")
    return Outcome(backup_request.target)


def is_backup_entry(name):
    parts = PurePosixPath(name).parts
    if name == DATABASE:
        return True
    return (
        len(parts) == 3
        and name == "/".join(parts)
        and parts[0] == "songs"
        and parts[1].isalnum()
        and is_song_file(parts[2])
    )


def fresh_folder(library):
    library.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
    return Path(mkdtemp(prefix=f"{library.name} {stamp} ", dir=library.parent))


def restore(restore_request):
    places = restore_request.places
    problem = "This backup cannot be restored. Nothing was changed."
    try:
        folder = fresh_folder(places.library)
        try:
            with zipfile.ZipFile(restore_request.path) as archive:
                entries = checked_entries(archive, is_backup_entry)
                if not any(entry.filename == DATABASE for entry in entries):
                    raise ValueError
                for entry in entries:
                    extract(archive, entry, folder / entry.filename)
            with closing(sqlite3.connect(folder / DATABASE)) as check:
                check.execute("SELECT count(*) FROM users").fetchone()
        except ARCHIVE_ERRORS:
            shutil.rmtree(folder, ignore_errors=True)
            return Outcome(None, problem)
        point_to(Places(folder, places.pointer))
    except OSError:
        return Outcome(None, problem)
    return Outcome(folder)


def move_library(move_request):
    places, target = move_request.places, move_request.target
    library = places.library.resolve()
    wanted = target.resolve()
    if wanted == library or library in wanted.parents:
        return Outcome(None, "Choose a folder outside the current library.")
    try:
        if wanted.exists() and any(wanted.iterdir()):
            return Outcome(None, "Choose an empty folder.")
        wanted.mkdir(parents=True, exist_ok=True)
        if songs_folder(library).exists():
            shutil.copytree(songs_folder(library), songs_folder(wanted))
        copy_database(move_request.database, wanted / DATABASE)
        point_to(Places(wanted, places.pointer))
    except ARCHIVE_ERRORS:
        return Outcome(None, "The library could not be moved. Nothing was changed.")
    return Outcome(wanted)
