import sqlite3
from contextlib import closing

MIGRATIONS = [
    [
        "CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT, color TEXT, last_used REAL,"
        " preferences TEXT)",
        "CREATE TABLE song_preferences("
        "user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, song_id TEXT,"
        " favourite INTEGER, bpm REAL, PRIMARY KEY(user_id, song_id))",
        "CREATE TABLE runs(id INTEGER PRIMARY KEY,"
        " user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, song_id TEXT,"
        " started_at TEXT, bpm REAL, song_bpm REAL, first_bar INTEGER, whole INTEGER,"
        " strictness TEXT, source TEXT, device TEXT, score REAL, summary TEXT, grades TEXT,"
        " hits TEXT)",
        "CREATE TABLE free_sessions(id INTEGER PRIMARY KEY,"
        " user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, started_at TEXT, bpm REAL,"
        " meter TEXT, grid TEXT, seconds REAL, hit_count INTEGER, on_time_share REAL,"
        " mean_offset REAL)",
        "CREATE TABLE practice_time("
        "user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, day TEXT, seconds REAL,"
        " PRIMARY KEY(user_id, day))",
        "CREATE TABLE settings(name TEXT PRIMARY KEY, doc TEXT)",
        "CREATE INDEX runs_by_song ON runs(user_id, song_id)",
    ],
]


def migrate(connection, migrations):
    with closing(connection.cursor()) as cursor:
        version = cursor.execute("PRAGMA user_version").fetchone()[0]
        for number, statements in enumerate(migrations[version:], version + 1):
            with connection:
                cursor.execute("BEGIN")
                for statement in statements:
                    cursor.execute(statement)
                cursor.execute(f"PRAGMA user_version = {number}")


def open_database(path, *, migrations=MIGRATIONS):
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA synchronous = FULL")
    migrate(connection, migrations)
    return connection
