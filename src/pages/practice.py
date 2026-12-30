from dataclasses import replace
from datetime import date, datetime

from src.chart.drums import DRUM_BY_NAME
from src.chart.midi_writer import PlayedHit, Recording, write_hits
from src.chart.model import BarRange
from src.chart.timing import bar_at, beats
from src.context import PracticeRoute, Route
from src.judging.model import STRICTNESS
from src.judging.score import BarInput, accuracy, bar_scores, summarise
from src.pages.common import page_header
from src.session import practice
from src.session.model import CountBeat, PracticeOptions, RecordRequest
from src.session.plan import place_at
from src.session.player import PlayerSetup, open_player
from src.stats.bests import best_by_tempo, is_new_best
from src.store import history, songs, users
from src.store.model import PracticeDay, RunQuery, SongPreference
from src.ui.chart_view import ChartData, ChartMarks, ExtraMark, Shadow
from src.ui.dialogs import PathRequest, ask_save_path
from src.ui.kit_view import KitData
from src.ui.practice import (
    PracticeLive,
    PracticeSetup,
    PracticeView,
    TrainerStatus,
    make_practice,
    meter_data,
)
from src.ui.song_map import SongMapData
from src.ui.summary import SummarySetup, SummaryView
from src.ui.theme import color_of_score
from src.ui.widgets import Screen, offset_text

SHADOW_SECONDS = 1.0
RUNNING = {"count_in", "playing"}
STATE_WORDS = {"soft": "too soft", "loud": "too loud", "extra": "not in the chart"}
BACKING_LABELS = {"midi": "MIDI tracks", "audio": "audio file", "none": "click only"}


def best_text(run_records, strictness):
    found = best_by_tempo(run_records, strictness)
    if not found:
        return ""
    best = max(found, key=lambda t: (t.score, t.bpm))
    return f"Best {best.score:.0f}% at {best.bpm:.0f} BPM"


def last_text(last):
    if last is None:
        return "—"
    name = DRUM_BY_NAME[last.drum].label
    if last.state == "extra":
        return f"{name} not in the chart"
    if last.offset is None:
        return f"{name} missed" if last.state == "missed" else f"{name} hit"
    word = STATE_WORDS.get(last.state)
    return f"{name} {offset_text(last.offset)}" + (f", {word}" if word else "")


def open_page(context, practice_route):
    profile, devices = context.profile, context.devices
    database, theme = profile.database, context.theme()
    song_id = practice_route.song_id
    outcome = songs.load_song(songs.SongRef(context.places.library, song_id))
    if outcome.problem:
        context.shell.toast(outcome.problem)
        context.go(Route("catalog"))
        return context.shell.screen()
    loaded = outcome.value
    chart, details = loaded.chart, loaded.details
    runs = history.runs(database, RunQuery(profile.user().id, song_id))
    selecting = False
    first_bar = None
    source = None
    saved_record = None
    new_best = False
    shown_extras = 0
    shadows = []
    finished_shown = False

    def options():
        preferences = profile.preferences()
        return PracticeOptions(
            chart,
            devices.engine.rate(),
            strictness=preferences.strictness,
            grades_dynamics=chart.has_dynamics,
            count_in=preferences.count_in,
            loop_count_in=preferences.loop_count_in,
        )

    def save_run(finished_practice):
        nonlocal saved_record, new_best
        record_request = RecordRequest(
            practice=finished_practice,
            user_id=profile.user().id,
            song_id=song_id,
            source=source or "keyboard",
            device=devices.midi_name() if source == "midi" else "Computer keyboard",
            started_at=datetime.now().isoformat(timespec="seconds"),
        )
        record = practice.run_record(record_request)
        new_best = is_new_best(record, runs)
        saved_record = history.add_run(database, record)
        runs.append(saved_record)
        header.show_best(best_text(runs, profile.preferences().strictness))

    def save_time(seconds):
        day = PracticeDay(date.today().isoformat(), seconds)
        history.add_practice_time(database, profile.user(), day)

    player = open_player(
        PlayerSetup(
            engine=devices.engine,
            worker=devices.worker,
            loaded_song=loaded,
            practice_options=options(),
            render=context.plugs.backings[details.backing_kind],
            drum_pcm=devices.drum_pcm,
            click_pcm=devices.click_pcm,
            audio_settings=profile.audio,
            calibration=devices.calibration,
            level_of=devices.level_of,
            save_run=save_run,
            save_time=save_time,
            lost_device=lambda: None,
        )
    )

    def practice_view():
        preferences = profile.preferences()
        drums = {note.drum for note in chart.notes}
        chart_data = ChartData(
            chart=chart,
            line_shapes=context.plugs.notations[preferences.notation_style],
            style=preferences.notation_style,
            bars_per_line=preferences.bars_per_line,
            notation_scale=preferences.notation_scale,
            show_sticking=preferences.show_sticking,
        )
        return PracticeView(
            chart_data=chart_data,
            sections=chart.sections,
            bar_count=len(chart.bars),
            kit=KitData(drums, devices.mapping().keys),
            preferences=preferences,
            audio=profile.audio(),
            song_bpm=chart.bpm,
            bpm_limits=practice.tempo_limits(chart),
            backing_label=BACKING_LABELS[details.backing_kind],
        )

    def marks(player_state):
        current = player_state.practice
        judging, run_plan = current.judging, current.run_plan
        states, extras, drawn = {}, [], []
        if judging:
            pass_index = player_state.place.pass_index
            states = {
                g.target.note_id: g.state
                for g in judging.grades
                if g.target.pass_index == pass_index and g.state != "waiting"
            }
            if run_plan.mode != "wait":
                extras = [
                    ExtraMark(place_at(run_plan, max(e.at, 0.0)).tick, e.drum)
                    for e in judging.extras
                    if e.pass_index == pass_index
                ]
            drawn = [
                Shadow(tick, drum, 1 - age / SHADOW_SECONDS) for tick, drum, age in shadows
            ]
        loop = current.loop
        label = ""
        if loop:
            label = "LOOP"
            if current.phase in RUNNING:
                label = f"LOOP · pass {player_state.place.pass_index + 1}"
        return ChartMarks(
            states=states,
            extras=extras,
            shadows=drawn,
            playhead=None if current.phase == "finished" else player_state.place.tick,
            loop=loop,
            loop_label=label,
            selected=first_bar,
        )

    def map_data(player_state, chart_marks):
        current = player_state.practice
        colors = {}
        if current.judging:
            bar_input = BarInput(current.judging, chart.notes, chart.bars)
            colors = {
                b.bar_index: color_of_score(theme, b.score) for b in bar_scores(bar_input)
            }
        tick = chart_marks.playhead
        return SongMapData(
            len(chart.bars),
            chart.sections,
            colors,
            current.loop,
            None if tick is None else bar_at(chart.bars, tick).index,
        )

    def beat_of(player_state):
        tick = player_state.place.tick
        starts = list(beats(bar_at(chart.bars, int(tick))))
        return CountBeat(sum(start <= tick for start in starts), len(starts))

    def status_text(current, problem):
        if current.message or problem:
            return current.message or problem
        if current.phase == "paused":
            return "Paused. Space resumes after a count-in."
        if current.phase == "preparing":
            return "Preparing the backing…"
        if selecting:
            return (
                "Click the last bar of the loop."
                if first_bar is not None
                else ("Click the first bar of the loop.")
            )
        if current.passes and current.run_plan and current.run_plan.loops:
            best = max(p.score for p in current.passes)
            return f"Last pass {current.passes[-1].score:.0f}% · best pass {best:.0f}%"
        return ""

    def trainer_status(current):
        state = current.trainer
        if state is None:
            return None
        return TrainerStatus(
            current.bpm,
            state.step_index + 1,
            len(state.tempos),
            state.successes,
            state.setup.needed,
            current.passes[-1].score if current.passes else None,
            state.done,
        )

    def live(player_state):
        current = player_state.practice
        judging = current.judging
        chart_marks = marks(player_state)
        windows = STRICTNESS[current.options.strictness]
        last = judging.last if judging else None
        count = player_state.count_beat.number if player_state.count_beat else None
        loop = current.loop
        return PracticeLive(
            phase=current.phase,
            bpm=current.bpm,
            mode=current.mode,
            marks=chart_marks,
            song_map=map_data(player_state, chart_marks),
            loop_text=f"Bars {loop.first + 1} – {loop.last + 1}" if loop else "Off",
            loop_on=loop is not None or selecting,
            accuracy=accuracy(judging) if judging else None,
            streak=judging.streak if judging else 0,
            meter=meter_data(theme, last, windows),
            last_text=last_text(last),
            count=count,
            beat=beat_of(player_state) if current.phase in RUNNING else None,
            trainer=trainer_status(current),
            status=status_text(current, player_state.problem),
        )

    def summary_view(current):
        judging = current.judging
        summary = summarise(judging)
        scores = bar_scores(BarInput(judging, chart.notes, chart.bars))
        worst = min(scores, key=lambda b: b.score, default=None)
        saved = practice.saved_run(current)
        mode = {"play": "RUN COMPLETE", "wait": "WAIT MODE", "listen": "LISTEN"}
        heading = (
            f"{mode[current.run_plan.mode]} · {current.bpm:.0f} BPM "
            f"({current.bpm / chart.bpm:.0%}) · {current.options.strictness.title()}"
        )
        note = "" if saved else "Not saved to history."
        return SummaryView(
            heading,
            summary,
            saved and new_best,
            current.bpm,
            note,
            worst.bar_index if worst and worst.score < 100 else None,
            saved,
        )

    def refresh(elapsed=0.0):
        nonlocal finished_shown
        player_state = player.state()
        screen.update(live(player_state))
        done = player_state.practice.phase == "finished"
        if done and not finished_shown:
            screen.summary.show(summary_view(player_state.practice))
        finished_shown = done

    def age_shadows(player_state, elapsed):
        nonlocal shadows, shown_extras
        judging = player_state.practice.judging
        shadows = [
            (tick, drum, age + elapsed)
            for tick, drum, age in shadows
            if age + elapsed < SHADOW_SECONDS
        ]
        if judging is None or player_state.practice.run_plan.mode != "wait":
            shown_extras = 0
            return
        shadows += [
            (player_state.place.tick, extra.drum, 0.0)
            for extra in judging.extras[shown_extras:]
        ]
        shown_extras = len(judging.extras)

    def frame(tick):
        nonlocal source
        for stroke in tick.strokes:
            source = stroke.source
            screen.hit(stroke.drum)
        age_shadows(player.frame(tick.strokes, elapsed=tick.elapsed), tick.elapsed)
        screen.frame(tick.elapsed)
        refresh()

    def remember_tempo():
        preferences = users.song_preferences(database, profile.user())
        found = preferences.get(song_id, SongPreference(song_id))
        bpm = player.state().practice.bpm
        users.save_song_preference(database, profile.user(), replace(found, bpm=bpm))

    def act(command, *arguments):
        command(*arguments)
        refresh()

    def play():
        nonlocal saved_record
        saved_record = None
        act(player.play)

    def restart():
        act(player.restart)

    def retry():
        if player.state().practice.phase == "finished":
            play()
        else:
            restart()
            if player.state().practice.phase == "stopped":
                play()

    def set_tempo(bpm):
        act(player.set_tempo, bpm)
        remember_tempo()

    def nudge_tempo(step):
        set_tempo(round(player.state().practice.bpm) + step)

    def set_loop(bar_range):
        nonlocal selecting, first_bar
        selecting, first_bar = False, None
        act(player.set_loop, bar_range)

    def start_selecting():
        nonlocal selecting, first_bar
        if player.state().practice.phase in RUNNING:
            return
        selecting, first_bar = True, None
        refresh()

    def loop_toggle(on):
        if on:
            start_selecting()
        else:
            set_loop(None)

    def clicked_bar(bar_index):
        nonlocal first_bar
        if player.state().practice.phase in RUNNING:
            return
        if not selecting:
            act(player.choose_bar, bar_index)
        elif first_bar is None:
            first_bar = bar_index
            refresh()
        else:
            set_loop(BarRange(min(first_bar, bar_index), max(first_bar, bar_index)))

    def set_audio(name, value):
        profile.save_audio(replace(profile.audio(), **{name: value}))
        player.apply_audio()

    def toggle_audio(name):
        set_audio(name, not getattr(profile.audio(), name))
        screen.show(practice_view())
        refresh()

    def set_volume(value):
        audio = profile.audio()
        profile.save_audio(replace(audio, buses=replace(audio.buses, backing=value / 100)))
        player.apply_audio()

    def set_preference(**values):
        profile.save_preferences(replace(profile.preferences(), **values))
        player.set_options(options())
        refresh()

    def set_mode(mode):
        act(player.set_mode, mode)

    def open_trainer():
        if player.state().practice.phase not in RUNNING:
            loop = player.state().practice.loop
            context.go(Route("trainer", PracticeRoute(song_id, loop=loop)))

    def results():
        if saved_record:
            context.go(Route("results", saved_record.id))

    def loop_bar(bar_index):
        if bar_index is not None:
            set_loop(BarRange(bar_index, bar_index))

    def export():
        current = player.state().practice
        if not current.hits:
            context.shell.toast("Play something first: there are no hits to save.")
            return
        path = ask_save_path(
            PathRequest(
                screen.widget, "Save my playing", "MIDI (*.mid)", f"{details.title}.mid"
            )
        )
        if path:
            hits = [PlayedHit(max(h.at, 0.0), h.drum, h.velocity or 90) for h in current.hits]
            path.write_bytes(write_hits(Recording(details.title, current.bpm, hits)))
            context.shell.toast(f"Saved {path.name}")

    def note_clicked(note_id):
        note = next(n for n in chart.notes if n.id == note_id)
        clicked_bar(bar_at(chart.bars, note.tick + 24).index)

    header = page_header(
        context,
        details.title,
        f"{details.artist} · {details.meter} · {len(chart.bars)} bars · "
        f"original {chart.bpm:.0f} BPM",
    )
    header.show_best(best_text(runs, profile.preferences().strictness))
    practice_setup = PracticeSetup(
        theme=theme,
        header=header,
        summary_setup=SummarySetup(theme, retry, results, loop_bar, export),
        on_play=play,
        on_restart=restart,
        on_tempo=set_tempo,
        on_bar=clicked_bar,
        on_note=note_clicked,
        on_loop_toggle=loop_toggle,
        on_audio=set_audio,
        on_volume=set_volume,
        on_count_in=lambda count_in: set_preference(count_in=count_in),
        on_loop_count_in=lambda on: set_preference(loop_count_in=on),
        on_mode=set_mode,
        on_strictness=lambda strictness: set_preference(strictness=strictness),
        on_trainer=open_trainer,
    )
    screen = make_practice(practice_setup)
    screen.show(practice_view())

    preference = users.song_preferences(database, profile.user()).get(song_id)
    bpm = practice_route.bpm or (preference.bpm if preference else None)
    if bpm:
        player.set_tempo(bpm)
    if practice_route.mode:
        player.set_mode(practice_route.mode)
    if practice_route.loop:
        player.set_loop(practice_route.loop)
    if practice_route.trainer:
        player.start_trainer(practice_route.trainer)
    elif practice_route.autoplay:
        player.play()
    refresh()

    actions = {
        "play": play,
        "restart": restart,
        "retry": retry,
        "tempo_up": lambda: nudge_tempo(1),
        "tempo_down": lambda: nudge_tempo(-1),
        "tempo_up_5": lambda: nudge_tempo(5),
        "tempo_down_5": lambda: nudge_tempo(-5),
        "tempo_reset": lambda: set_tempo(chart.bpm),
        "loop_select": start_selecting,
        "loop_clear": lambda: set_loop(None),
        "metronome": lambda: toggle_audio("metronome_on"),
        "song_drums": lambda: toggle_audio("song_drums_on"),
        "backing": lambda: toggle_audio("backing_on"),
        "mode_play": lambda: set_mode("play"),
        "mode_wait": lambda: set_mode("wait"),
        "mode_listen": lambda: set_mode("listen"),
        "trainer": open_trainer,
        "enter": results,
        "save_playing": export,
    }
    return Screen(screen.widget, frame=frame, actions=actions, close=player.close)
