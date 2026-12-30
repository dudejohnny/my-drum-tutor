from dataclasses import replace
from datetime import date, datetime

from src.chart.derive import add_fix, undo_fix
from src.chart.model import BarRange
from src.chart.timing import bar_at
from src.context import PracticeRoute, Route
from src.pages.chart_editing import Draft, fix_rows
from src.pages.common import (
    ExportedPlaying,
    PlayRequest,
    chart_data_for,
    export_playing,
    page_header,
    player_for,
)
from src.pages.practice_live import (
    RUNNING,
    SHADOW_SECONDS,
    LiveInput,
    SummaryInput,
    WrongHit,
    best_text,
    live_view,
    summary_view,
)
from src.session import practice
from src.session.model import PracticeOptions, RecordRequest
from src.stats.bests import is_new_best
from src.store import history, songs, users
from src.store.model import PracticeDay, RunQuery, SongPreference
from src.ui.chart_fixes import (
    FixPanelSetup,
    NoteMenuRequest,
    fix_list,
    note_menu,
)
from src.ui.kit_view import KitData
from src.ui.practice import (
    PracticeSetup,
    PracticeView,
    make_practice,
)
from src.ui.summary import SummarySetup
from src.ui.widgets import Screen

BACKING_LABELS = {"midi": "MIDI tracks", "audio": "audio file", "none": "click only"}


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
    wrong_hits = []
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

    player = player_for(context, PlayRequest(loaded, options(), save_run, save_time))

    def reopen(editing):
        loop = player.state().practice.loop
        context.go(Route("practice", PracticeRoute(song_id, loop=loop, editing=editing)))

    def save_recipe(recipe):
        songs.save_details(context.places.library, replace(details, recipe=recipe))
        reopen(True)

    def fix_widget():
        if not practice_route.editing:
            return None
        draft = Draft(details, loaded.source, chart, None)
        panel_setup = FixPanelSetup(
            lambda fix: save_recipe(undo_fix(details.recipe, fix)),
            lambda: save_recipe(replace(details.recipe, fixes=[])),
        )
        return fix_list(panel_setup, list(fix_rows(draft)))

    def practice_view():
        preferences = profile.preferences()
        drums = {note.drum for note in chart.notes}
        return PracticeView(
            chart_data=chart_data_for(context, chart),
            sections=chart.sections,
            bar_count=len(chart.bars),
            kit=KitData(drums, devices.mapping().keys),
            preferences=preferences,
            audio=profile.audio(),
            song_bpm=chart.bpm,
            bpm_limits=practice.tempo_limits(chart),
            backing_label=BACKING_LABELS[details.backing_kind],
            fix_widget=fix_widget(),
        )

    def refresh(elapsed=0.0):
        nonlocal finished_shown
        player_state = player.state()
        live_input = LiveInput(
            theme=theme,
            chart=chart,
            player_state=player_state,
            selecting=selecting,
            first_bar=first_bar,
            wrong_hits=wrong_hits,
        )
        screen.update(live_view(live_input))
        done = player_state.practice.phase == "finished"
        if done and not finished_shown:
            summary_input = SummaryInput(player_state.practice, new_best)
            screen.summary.show(summary_view(summary_input))
        finished_shown = done

    def age_wrong_hits(player_state, elapsed):
        nonlocal wrong_hits, shown_extras
        judging = player_state.practice.judging
        wrong_hits = [
            replace(hit, age=hit.age + elapsed)
            for hit in wrong_hits
            if hit.age + elapsed < SHADOW_SECONDS
        ]
        if judging is None or player_state.practice.run_plan.mode != "wait":
            shown_extras = 0
            return
        wrong_hits += [
            WrongHit(player_state.place.tick, extra.drum, 0.0)
            for extra in judging.extras[shown_extras:]
        ]
        shown_extras = len(judging.extras)

    def frame(tick):
        nonlocal source
        for stroke in tick.strokes:
            source = stroke.source
            screen.hit(stroke.drum)
        age_wrong_hits(player.frame(tick.strokes, elapsed=tick.elapsed), tick.elapsed)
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

    def open_settings():
        current = player.state().practice
        context.memory.settings_return = Route(
            "practice",
            PracticeRoute(
                song_id,
                mode=current.mode,
                loop=current.loop,
                bpm=None if current.trainer else current.bpm,
                editing=practice_route.editing,
            ),
        )
        context.go(Route("settings"))

    def results():
        if saved_record:
            context.go(Route("results", saved_record.id))

    def loop_bar(bar_index):
        if bar_index is not None:
            set_loop(BarRange(bar_index, bar_index))

    def export():
        current = player.state().practice
        export_playing(context, ExportedPlaying(details.title, current.bpm, current.hits))

    def note_clicked(note_id):
        note = next(n for n in chart.notes if n.id == note_id)
        if practice_route.editing and player.state().practice.phase not in RUNNING:

            def fixed(fix):
                save_recipe(add_fix(details.recipe, fix))

            note_menu(NoteMenuRequest(screen.widget, note, fixed))
            return
        clicked_bar(bar_at(chart.bars, note.tick + 24).index)

    header = page_header(
        context,
        details.title,
        f"{details.artist} · {details.meter} · {len(chart.bars)} bars · "
        f"original {chart.bpm:.0f} BPM",
        open_settings=open_settings,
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
        on_edit=lambda: reopen(not practice_route.editing),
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
        "settings": open_settings,
    }
    return Screen(screen.widget, frame=frame, actions=actions, close=player.close)
