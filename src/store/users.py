import json
import time

from src.store.codec import decode, encode
from src.store.model import Preferences, SongPreference, User

COLORS = ["#5B9BFF", "#3DCC7E", "#F5A33B", "#F04D6A", "#8E6BFF", "#35C2C9"]
FIRST_NAME = "Player 1"


def list_users(database):
    rows = database.execute("SELECT id, name, color FROM users ORDER BY id")
    return [User(row["id"], row["name"], row["color"]) for row in rows]


def add_user(database, user):
    with database:
        cursor = database.execute(
            "INSERT INTO users(name, color, last_used, preferences) VALUES(?, ?, 0, '{}')",
            (user.name, user.color),
        )
    return User(cursor.lastrowid, user.name, user.color)


def ensure_user(database):
    if not list_users(database):
        add_user(database, User(None, FIRST_NAME, COLORS[0]))


def update_user(database, user):
    with database:
        database.execute(
            "UPDATE users SET name = ?, color = ? WHERE id = ?",
            (user.name, user.color, user.id),
        )


def remove_user(database, user):
    assert len(list_users(database)) > 1
    with database:
        database.execute("DELETE FROM users WHERE id = ?", (user.id,))


def touch_user(database, user):
    with database:
        database.execute("UPDATE users SET last_used = ? WHERE id = ?", (time.time(), user.id))


def last_user(database):
    row = database.execute(
        "SELECT id, name, color FROM users ORDER BY last_used DESC, id LIMIT 1"
    ).fetchone()
    return User(row["id"], row["name"], row["color"])


def load_preferences(database, user):
    row = database.execute("SELECT preferences FROM users WHERE id = ?", (user.id,)).fetchone()
    return decode(Preferences, json.loads(row["preferences"] or "{}"))


def save_preferences(database, user, preferences):
    with database:
        database.execute(
            "UPDATE users SET preferences = ? WHERE id = ?",
            (json.dumps(encode(preferences)), user.id),
        )


def song_preferences(database, user):
    rows = database.execute(
        "SELECT song_id, favourite, bpm FROM song_preferences WHERE user_id = ?", (user.id,)
    )
    return {
        row["song_id"]: SongPreference(row["song_id"], bool(row["favourite"]), row["bpm"])
        for row in rows
    }


def save_song_preference(database, user, song_preference):
    with database:
        database.execute(
            "INSERT INTO song_preferences(user_id, song_id, favourite, bpm) VALUES(?,?,?,?) "
            "ON CONFLICT(user_id, song_id) DO UPDATE SET "
            "favourite = excluded.favourite, bpm = excluded.bpm",
            (
                user.id,
                song_preference.song_id,
                song_preference.favourite,
                song_preference.bpm,
            ),
        )
