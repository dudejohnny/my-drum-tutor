from datetime import datetime, timedelta

from src.judging.model import STRICTNESS, Grade, Target
from src.judging.score import Summary
from src.store import history, songs
from src.store.model import PracticeDay, RunRecord


def grades_of(chart, *, missed_every):
    windows = STRICTNESS["standard"]
    for i, note in enumerate(chart.notes):
        target = Target(note.id, 0, 0.0, note.drum, note.level, "none", 0)
        if i % missed_every == 0:
            yield Grade(target, "missed", None, None)
        else:
            yield Grade(target, "on_time", windows.on_time / 4, 90)


def add_runs(context, song_id, scores):
    library, profile = context.places.library, context.profile
    chart = songs.load_song(songs.SongRef(library, song_id)).value.chart
    for days_ago, score in enumerate(reversed(scores)):
        started = datetime.now() - timedelta(days=days_ago)
        history.add_run(
            profile.database,
            RunRecord(
                id=None,
                user_id=profile.user().id,
                song_id=song_id,
                started_at=started.isoformat(timespec="seconds"),
                bpm=80.0,
                song_bpm=80.0,
                first_bar=0,
                whole=True,
                strictness="standard",
                source="midi",
                device="Test kit",
                score=score,
                summary=Summary(score, 1, {"missed": 3}, 0.01, 0.01, 5),
                grades=list(grades_of(chart, missed_every=3)),
                hits=[],
            ),
        )
        day = PracticeDay(started.date().isoformat(), 300.0 + 100 * days_ago)
        history.add_practice_time(profile.database, profile.user(), day)
