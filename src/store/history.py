import json
from dataclasses import asdict, fields, make_dataclass, replace

from src.judging.model import Grade, Hit, Target
from src.judging.score import Counts, Summary
from src.store.codec import decode
from src.store.model import FreeSession, PracticeDay, RunRecord

Where = make_dataclass("Where", ["clause", "values"], frozen=True, slots=True)

RUN_COLUMNS = [field.name for field in fields(RunRecord) if field.name != "id"]
SESSION_COLUMNS = [field.name for field in fields(FreeSession) if field.name != "id"]


def insert(database, table, columns, values):
    names = ", ".join(columns)
    marks = ", ".join("?" for _ in columns)
    with database:
        cursor = database.execute(f"INSERT INTO {table}({names}) VALUES({marks})", values)
    return cursor.lastrowid


def add_run(database, run_record):
    doc = asdict(run_record)
    for name in ["summary", "grades", "hits"]:
        doc[name] = json.dumps(doc[name])
    number = insert(database, "runs", RUN_COLUMNS, [doc[name] for name in RUN_COLUMNS])
    return replace(run_record, id=number)


def summary_from(doc):
    return decode(Summary, doc | {"counts": decode(Counts, doc["counts"])})


def grade_from(doc):
    return decode(Grade, doc | {"target": decode(Target, doc["target"])})


def run_from(row):
    doc = dict(row)
    doc["whole"] = bool(doc["whole"])
    doc["summary"] = summary_from(json.loads(doc["summary"]))
    doc["grades"] = [grade_from(g) for g in json.loads(doc["grades"])]
    doc["hits"] = [decode(Hit, h) for h in json.loads(doc["hits"])]
    return RunRecord(**doc)


def where(run_query):
    wanted = [
        ("user_id = ?", run_query.user_id),
        ("song_id = ?", run_query.song_id),
        ("started_at >= ?", run_query.since),
    ]
    used = [(clause, value) for clause, value in wanted if value is not None]
    clause = " AND ".join(clause for clause, _ in used)
    return Where(f"WHERE {clause}" if clause else "", [value for _, value in used])


def runs(database, run_query):
    found = where(run_query)
    rows = database.execute(
        f"SELECT * FROM runs {found.clause} ORDER BY started_at, id", found.values
    )
    return [run_from(row) for row in rows]


def delete_run(database, run_record):
    with database:
        database.execute("DELETE FROM runs WHERE id = ?", (run_record.id,))


def clear_song(database, run_query):
    assert run_query.song_id and run_query.user_id is not None
    with database:
        database.execute(
            "DELETE FROM runs WHERE user_id = ? AND song_id = ?",
            (run_query.user_id, run_query.song_id),
        )


def add_practice_time(database, user, practice_day):
    with database:
        database.execute(
            "INSERT INTO practice_time(user_id, day, seconds) VALUES(?, ?, ?) "
            "ON CONFLICT(user_id, day) DO UPDATE SET seconds = seconds + excluded.seconds",
            (user.id, practice_day.day, practice_day.seconds),
        )


def practice_days(database, user):
    rows = database.execute(
        "SELECT day, seconds FROM practice_time WHERE user_id = ? ORDER BY day", (user.id,)
    )
    return [PracticeDay(row["day"], row["seconds"]) for row in rows]


def add_free_session(database, free_session):
    doc = asdict(free_session)
    values = [doc[name] for name in SESSION_COLUMNS]
    number = insert(database, "free_sessions", SESSION_COLUMNS, values)
    return replace(free_session, id=number)


def free_sessions(database, user):
    rows = database.execute(
        "SELECT * FROM free_sessions WHERE user_id = ? ORDER BY started_at", (user.id,)
    )
    return [FreeSession(**dict(row)) for row in rows]
