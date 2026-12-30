from datetime import date
from statistics import fmean

from src.chart.drums import DRUM_BY_NAME
from src.chart.model import BarRange
from src.context import PracticeRoute, Route
from src.pages.common import page_header
from src.stats.bests import counted
from src.stats.calendar import CalendarInput, SeriesInput, day_series, month_days
from src.stats.weak_spots import WeakInput, recent, weak_drums, weak_section
from src.store import history, songs
from src.store.model import RunQuery
from src.ui.statistics import (
    StatisticsSetup,
    StatisticsView,
    WeakRow,
    make_statistics,
)
from src.ui.widgets import Screen, duration_text

DAYS = 30
TREND_DAYS = 14
WEAK_SONGS = 5


def open_page(context, argument):
    profile = context.profile
    database, library = profile.database, context.places.library
    user = profile.user()
    today = date.today()
    year, month = today.year, today.month
    practice_days = history.practice_days(database, user)
    runs = history.runs(database, RunQuery(user_id=user.id))
    strictness = profile.preferences().strictness

    def weak_songs():
        by_song = {}
        for run in runs:
            by_song.setdefault(run.song_id, []).append(run)
        scored = sorted(
            (fmean(r.score for r in recent(found)), song_id, found)
            for song_id, found in by_song.items()
        )
        for score, song_id, found in scored[:WEAK_SONGS]:
            outcome = songs.load_song(songs.SongRef(library, song_id))
            if outcome.problem or score >= 90:
                continue
            weakest = weak_section(WeakInput(found, outcome.value.chart))
            loop, action = None, "Practise"
            if weakest:
                section = weakest.section
                loop = BarRange(section.first_bar, section.last_bar)
                action = f"Loop {section.name}"
            yield WeakRow(outcome.value.details.title, score, action, song_id, loop)

    def view():
        series = day_series(SeriesInput(today, DAYS, practice_days))
        by_day = {}
        for run in counted(runs, strictness):
            by_day.setdefault(run.started_at[:10], []).append(run.score)
        trend_days = sorted(by_day)[-TREND_DAYS:]
        total = sum(day.seconds for day in practice_days)
        return StatisticsView(
            minutes=[day.seconds / 60 for day in series],
            minute_labels=[
                f"{day.date:%d %b}" if i % 7 == 1 else "" for i, day in enumerate(series)
            ],
            total_text=f"{duration_text(total)} in all",
            month_name=f"{date(year, month, 1):%B %Y}",
            month_days=month_days(CalendarInput(year, month, practice_days)),
            trend=[fmean(by_day[day]) for day in trend_days],
            trend_labels=[
                f"{date.fromisoformat(day):%d %b}" if i % 3 == 0 else ""
                for i, day in enumerate(trend_days)
            ],
            weak_drums=[
                WeakRow(DRUM_BY_NAME[weak.drum].label, weak.score, "", None, None)
                for weak in weak_drums(runs)
            ],
            weak_songs=list(weak_songs()),
        )

    def turn(step):
        nonlocal year, month
        year, month = divmod(year * 12 + month - 1 + step, 12)
        month += 1
        screen.show(view())

    def loop(weak_row):
        context.go(Route("practice", PracticeRoute(weak_row.song_id, loop=weak_row.loop)))

    header = page_header(context, "Statistics", f"Practice by {user.name}")
    screen = make_statistics(StatisticsSetup(context.theme(), header, turn, loop))
    screen.show(view())
    return Screen(screen.widget)
