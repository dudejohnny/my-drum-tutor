from dataclasses import replace
from datetime import date, datetime

from src.chart.drums import DRUMS
from src.judging.model import STRICTNESS
from src.judging.score import drum_scores, offset_histogram
from src.pages.common import page_header
from src.session import free_play
from src.session.model import TempoLimits
from src.session.player import FreePlayerSetup, open_free_player
from src.store import history
from src.store.model import FreeSession, PracticeDay
from src.ui.free_grid import GridData, GridDot
from src.ui.free_play import (
    ControlsView,
    FreeSetupUi,
    FreeView,
    SessionView,
    make_free_play,
)
from src.ui.practice import meter_data
from src.ui.widgets import Screen, offset_text

BPM_LIMITS = TempoLimits(30, 250)
LANES = ["hihat_closed", "snare", "kick"]


def lanes_of(dots):
    used = {dot.drum for dot in dots} | set(LANES)
    ordered = sorted(DRUMS, key=lambda drum: -drum.step)
    return [drum.name for drum in ordered if drum.name in used]


def grid_data_of(current):
    setup = current.setup
    grades = current.judging.grades if current.judging else []
    dots = [
        GridDot(grade.target.at + grade.offset, grade.target.drum, grade.state)
        for grade in grades
    ]
    playing = current.phase == "playing"
    return GridData(
        dots=dots,
        lanes=lanes_of(dots),
        bar_seconds=free_play.bar_seconds(setup),
        grid_seconds=free_play.grid_seconds(setup),
        beats=setup.numerator,
        bars_per_row=free_play.BARS_PER_PAGE,
        playhead=current.run_at if playing else None,
    )


def open_page(context, argument):
    profile, devices = context.profile, context.devices
    database = profile.database
    theme = context.theme()
    meter, grid, bpm = "4/4", "eighths", 90

    def setup():
        preferences = profile.preferences()
        numerator, denominator = map(int, meter.split("/"))
        return free_play.FreeSetup(
            bpm,
            numerator,
            denominator,
            grid,
            STRICTNESS[preferences.strictness],
            devices.engine.rate(),
            max(1, preferences.count_in),
        )

    def save_free(finished):
        stats = free_play.stats_of(finished)
        history.add_free_session(
            database,
            FreeSession(
                id=None,
                user_id=profile.user().id,
                started_at=datetime.now().isoformat(timespec="seconds"),
                bpm=finished.setup.bpm,
                meter=f"{finished.setup.numerator}/{finished.setup.denominator}",
                grid=finished.setup.grid,
                seconds=stats.seconds,
                hit_count=stats.hit_count,
                on_time_share=stats.on_time_share,
                mean_offset=stats.mean_offset,
            ),
        )

    def save_time(seconds):
        day = PracticeDay(date.today().isoformat(), seconds)
        history.add_practice_time(database, profile.user(), day)

    player = open_free_player(
        FreePlayerSetup(
            engine=devices.engine,
            free_setup=setup(),
            click_pcm=devices.click_pcm,
            audio_settings=profile.audio,
            calibration=devices.calibration,
            save_free=save_free,
            save_time=save_time,
            lost_device=devices.watch(),
        )
    )

    def session_view():
        current = player.state()
        stats = free_play.stats_of(current)
        judging = current.judging
        windows = current.setup.windows
        last = judging.last if judging else None
        text = "—"
        if last:
            name = next(d.label for d in DRUMS if d.name == last.drum)
            text = f"{name} {offset_text(last.offset)}"
        return SessionView(
            grid_data=grid_data_of(current),
            share=stats.on_time_share,
            hit_count=stats.hit_count,
            mean_offset=stats.mean_offset,
            spread=stats.spread,
            seconds=stats.seconds,
            histogram=offset_histogram(judging) if judging else [0] * 20,
            windows=windows,
            drum_scores=drum_scores(judging) if judging else [],
            last_text=text,
            meter=meter_data(theme, last, windows),
        )

    def view():
        playing = player.state().phase == "playing"
        return FreeView(
            ControlsView(
                playing,
                bpm,
                BPM_LIMITS,
                meter,
                grid,
                free_play.METERS,
                list(free_play.GRIDS),
                profile.audio().metronome_on,
            ),
            session_view(),
        )

    def show():
        screen.show(view())

    def play():
        if player.state().phase == "playing":
            player.stop()
        else:
            player.configure(setup())
            player.play()
        show()

    def configure(**values):
        nonlocal meter, grid, bpm
        if player.state().phase == "playing":
            return
        meter = values.get("meter", meter)
        grid = values.get("grid", grid)
        bpm = min(max(values.get("bpm", bpm), BPM_LIMITS.low), BPM_LIMITS.high)
        player.configure(setup())
        show()

    def metronome(on):
        profile.save_audio(replace(profile.audio(), metronome_on=on))
        player.apply_audio()
        show()

    def frame(tick):
        if player.state().phase != "playing":
            return
        player.frame(tick.strokes, elapsed=tick.elapsed)
        if player.state().phase == "playing":
            screen.update(session_view())
        else:
            show()

    screen = make_free_play(
        FreeSetupUi(
            theme,
            page_header(context, "Free play", "No song · just you and the click"),
            play,
            lambda value: configure(bpm=value),
            lambda value: configure(meter=value),
            lambda value: configure(grid=value),
            metronome,
        )
    )
    show()
    actions = {
        "play": play,
        "metronome": lambda: metronome(not profile.audio().metronome_on),
        "tempo_up": lambda: configure(bpm=bpm + 1),
        "tempo_down": lambda: configure(bpm=bpm - 1),
        "tempo_up_5": lambda: configure(bpm=bpm + 5),
        "tempo_down_5": lambda: configure(bpm=bpm - 5),
    }
    return Screen(screen.widget, frame=frame, actions=actions, close=player.close)
