from src.content.build import CONTENT_VERSION, PIECES, build
from src.store import settings, songs
from src.store.database import open_database
from src.store.model import Seeded

DATABASE = "tutor.db"


def install_content(database, library):
    if settings.load_seeded(database).version:
        return []
    outcomes = [songs.add_song(library, build(piece)) for piece in PIECES]
    problems = [outcome.problem for outcome in outcomes if outcome.problem]
    if not problems:
        settings.save_seeded(database, Seeded(CONTENT_VERSION))
    return problems


def open_library(places):
    places.library.mkdir(parents=True, exist_ok=True)
    database = open_database(places.library / DATABASE)
    songs.sweep(places.library)
    return database
