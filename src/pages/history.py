from datetime import date, datetime, timedelta
from operator import attrgetter

from src.context import Route
from src.pages.common import page_header
from src.store import history, songs
from src.store.model import RunQuery
from src.ui.dialogs import ConfirmRequest, confirm
from src.ui.history import HistoryRow, HistorySetup, HistoryView, make_history
from src.ui.widgets import Choice, Screen

FREE = "free play"


def when_text(started_at):
    return f"{datetime.fromisoformat(started_at):%d %b %Y, %H:%M}"


def run_row(run_record, title):
    return HistoryRow(
        run_id=run_record.id,
        when=when_text(run_record.started_at),
        title=title,
        tempo=f"{run_record.bpm:.0f} BPM",
        part="Whole song" if run_record.whole else f"From bar {run_record.first_bar + 1}",
        strictness=run_record.strictness.title(),
        device=run_record.device,
        score=f"{run_record.score:.0f}%",
        stars=run_record.summary.stars,
    )


def session_row(free_session):
    return HistoryRow(
        run_id=None,
        when=when_text(free_session.started_at),
        title="Free play",
        tempo=f"{free_session.bpm:.0f} BPM",
        part=f"{free_session.meter} {free_session.grid}",
        strictness=f"{free_session.hit_count} hits",
        device=f"{free_session.mean_offset * 1000:+.0f} ms average",
        score=f"{free_session.on_time_share:.0%} on time",
        stars=0,
    )


def open_page(context, argument):
    profile = context.profile
    database = profile.database
    titles = {s.id: s.title for s in songs.list_songs(context.places.library).songs}
    song, period = None, 0
    runs = []

    def since():
        if not period:
            return ""
        return (date.today() - timedelta(days=period - 1)).isoformat()

    def view():
        nonlocal runs
        user = profile.user()
        runs = history.runs(database, RunQuery(user_id=user.id))
        entries = [
            (run.started_at, run.song_id, run_row(run, titles.get(run.song_id, "Removed")))
            for run in runs
        ]
        entries += [
            (session.started_at, FREE, session_row(session))
            for session in history.free_sessions(database, user)
        ]
        newest = sorted(entries, key=lambda entry: entry[0], reverse=True)
        rows = [
            history_row
            for started_at, song_id, history_row in newest
            if song in (None, song_id) and started_at >= since()
        ]
        played = sorted(
            {Choice(run.song_id, titles.get(run.song_id, "Removed")) for run in runs},
            key=attrgetter("label"),
        )
        if any(song_id == FREE for _, song_id, _ in entries):
            played.append(Choice(FREE, "Free play"))
        has_runs = any(run.song_id == song for run in runs)
        return HistoryView(rows, played, song, period, has_runs)

    def show():
        screen.show(view())

    def pick_song(value):
        nonlocal song
        song = value
        show()

    def pick_period(value):
        nonlocal period
        period = value
        show()

    def delete(run_id):
        run = next(r for r in runs if r.id == run_id)
        request = ConfirmRequest(
            screen.widget,
            "Delete this run?",
            f"{titles.get(run.song_id, 'Removed')}, {when_text(run.started_at)}.",
            "Delete",
        )
        if confirm(request):
            history.delete_run(database, run)
            show()

    def clear_song():
        request = ConfirmRequest(
            screen.widget,
            f"Clear the history of “{titles.get(song, 'Removed')}”?",
            f"Every run of this song by {profile.user().name} is deleted.",
            "Clear",
        )
        if confirm(request):
            history.clear_song(database, RunQuery(profile.user().id, song))
            pick_song(None)

    header = page_header(context, "History", "Every run you finished")
    screen = make_history(
        HistorySetup(
            header,
            pick_song,
            pick_period,
            lambda run_id: context.go(Route("results", run_id)),
            delete,
            clear_song,
        )
    )
    show()
    return Screen(screen.widget)
