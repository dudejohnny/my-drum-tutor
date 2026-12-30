from dataclasses import replace

from src.context import PracticeRoute, Route
from src.judging import trainer
from src.pages.common import page_header
from src.session import practice
from src.store import songs
from src.ui.trainer_setup import (
    TrainerForm,
    TrainerUi,
    TrainerView,
    make_trainer_setup,
)
from src.ui.widgets import Screen


def trainer_setup_of(trainer_view):
    form = trainer_view.form
    return trainer.TrainerSetup(
        song_bpm=trainer_view.song_bpm,
        start_bpm=min(form.start_bpm, form.end_bpm),
        end_bpm=max(form.start_bpm, form.end_bpm),
        step=form.step,
        step_unit=form.step_unit,
        success_score=form.success_score,
        needed=form.needed,
    )


def open_page(context, practice_route):
    loaded = songs.load_song(
        songs.SongRef(context.places.library, practice_route.song_id)
    ).value
    chart = loaded.chart
    loop = practice_route.loop

    def view_of(form):
        trainer_view = TrainerView(form, loop, chart.bpm, practice.tempo_limits(chart), [])
        return replace(trainer_view, tempos=trainer.tempos(trainer_setup_of(trainer_view)))

    current = view_of(
        TrainerForm(loop is not None, round(chart.bpm * 0.6), round(chart.bpm), 4, "bpm", 90, 2)
    )

    def back(**values):
        route = PracticeRoute(practice_route.song_id, loop=loop)
        context.go(Route("practice", replace(route, **values)))

    def change(form):
        nonlocal current
        current = view_of(form)
        screen.show(current)

    def start():
        back(
            loop=loop if current.form.use_loop else None,
            trainer=trainer_setup_of(current),
        )

    header = page_header(context, loaded.details.title, "Speed trainer", back=back)
    screen = make_trainer_setup(TrainerUi(context.theme(), header, change, start, back))
    screen.show(current)
    return Screen(screen.widget, actions={"enter": start, "back": back})
