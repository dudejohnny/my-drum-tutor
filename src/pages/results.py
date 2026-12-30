from dataclasses import replace
from datetime import datetime
from operator import attrgetter

from src.chart.model import BarRange
from src.context import PracticeRoute, Route
from src.judging.model import STRICTNESS, JudgeSetup
from src.judging.score import (
    BarInput,
    bar_scores,
    drum_scores,
    offset_histogram,
    restored_judging,
)
from src.pages.common import ExportedPlaying, export_playing, page_header
from src.stats.bests import counted, is_new_best
from src.stats.suggestions import SuggestionInput, suggest
from src.stats.weak_spots import WeakInput, weak_section
from src.store import history, songs
from src.store.model import RunQuery
from src.ui.results import ResultsSetup, ResultsView, make_results
from src.ui.widgets import Screen

TREND = 10


def tempo_labels(run_records):
    previous = None
    for run in run_records:
        yield f"{run.bpm:.0f} BPM" if run.bpm != previous else ""
        previous = run.bpm


def open_page(context, run_id):
    profile = context.profile
    database = profile.database
    found = history.runs(database, RunQuery(user_id=profile.user().id))
    run = next((r for r in found if r.id == run_id), None)
    outcome = run and songs.load_song(songs.SongRef(context.places.library, run.song_id))
    if outcome is None or outcome.problem:
        context.shell.toast(outcome.problem if outcome else "That run is gone.")
        context.go(Route("catalog"))
        return context.shell.screen()
    loaded = outcome.value
    chart = loaded.chart
    same_song = [r for r in found if r.song_id == run.song_id]
    earlier = [r for r in same_song if r.started_at <= run.started_at and r.id != run.id]
    previous = [r.score for r in counted(earlier, run.strictness) if r.bpm == run.bpm]
    windows = STRICTNESS[run.strictness]
    judging = restored_judging(run.grades, JudgeSetup([], windows, True))
    weakest = weak_section(WeakInput([run], chart))
    suggestions = suggest(SuggestionInput(run.score, run.bpm, run.song_bpm, weakest))
    recent = counted(same_song, run.strictness)[-TREND:]
    started = datetime.fromisoformat(run.started_at)
    part = "full song" if run.whole else f"from bar {run.first_bar + 1}"
    header = page_header(
        context,
        loaded.details.title,
        f"{profile.user().name} · {part} · {run.bpm:.0f} BPM "
        f"({run.bpm / run.song_bpm:.0%}) · {run.strictness.title()} · "
        f"{started:%d %b %Y, %H:%M}",
    )

    def practise(**values):
        route = PracticeRoute(run.song_id, mode="play", bpm=run.bpm)
        context.go(Route("practice", replace(route, **values)))

    def take(suggestion):
        match suggestion.kind:
            case "loop":
                practise(loop=suggestion.bar_range)
            case "faster":
                practise(bpm=suggestion.bpm, autoplay=True)
            case _:
                practise(autoplay=True)

    def export():
        hits = sorted(run.hits, key=attrgetter("at"))
        export_playing(context, ExportedPlaying(loaded.details.title, run.bpm, hits))

    results_setup = ResultsSetup(
        context.theme(),
        header,
        lambda index: practise(loop=BarRange(index, index)),
        take,
        export,
    )
    screen = make_results(results_setup)
    screen.show(
        ResultsView(
            run,
            is_new_best(run, earlier),
            max(previous, default=None),
            drum_scores(judging),
            bar_scores(BarInput(judging, chart.notes, chart.bars)),
            len(chart.bars),
            weakest.section.name if weakest else None,
            offset_histogram(judging),
            windows,
            [r.score for r in recent],
            list(tempo_labels(recent)),
            suggestions,
        )
    )
    actions = {
        "enter": lambda: take(suggestions[0]),
        "retry": lambda: practise(autoplay=True),
        "save_playing": export,
    }
    return Screen(screen.widget, actions=actions)
