from dataclasses import make_dataclass, replace

from src.audio.clock import ClockLine, ClockView, adapt, run_seconds
from src.audio.model import (
    Backing,
    BackingRequest,
    ClickRequest,
    DrumRequest,
    Halt,
    Play,
    SetBuses,
    Shift,
    Shot,
)
from src.audio.worker import Job
from src.chart.model import bar_end
from src.chart.timing import seconds_at
from src.judging.model import Hit
from src.session import free_play, practice
from src.session.model import (
    CountInInput,
    FrameInput,
    HaltEngine,
    Place,
    Prepare,
    SavePracticeTime,
    SaveRun,
    StartEngine,
    TimelineInput,
)
from src.session.plan import (
    click_cues,
    count_in_beat,
    drum_cues,
    frames_of,
    lead_cues,
    place_at,
    timeline,
)

PlayerSetup = make_dataclass(
    "PlayerSetup",
    [
        "engine",
        "worker",
        "loaded_song",
        "practice_options",
        "render",
        "drum_pcm",
        "click_pcm",
        "audio_settings",
        "calibration",
        "level_of",
        "save_run",
        "save_time",
        "lost_device",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
FreePlayerSetup = make_dataclass(
    "FreePlayerSetup",
    [
        "engine",
        "free_setup",
        "click_pcm",
        "audio_settings",
        "calibration",
        "save_free",
        "save_time",
        "lost_device",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
PlayerState = make_dataclass(
    "PlayerState",
    ["practice", "place", "count_beat", "run_at", "problem"],
    frozen=True,
    slots=True,
)
Player = make_dataclass(
    "Player",
    [
        "state",
        "frame",
        "play",
        "restart",
        "choose_bar",
        "set_tempo",
        "set_loop",
        "set_mode",
        "start_trainer",
        "stop_trainer",
        "set_options",
        "apply_audio",
        "set_details",
        "close",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
FreePlayer = make_dataclass(
    "FreePlayer",
    ["state", "frame", "play", "stop", "configure", "apply_audio", "close"],
    frozen=True,
    slots=True,
    kw_only=True,
)
Tracker = make_dataclass(
    "Tracker",
    ["expect_play", "started", "update", "run_at"],
    frozen=True,
    slots=True,
)
ShotInput = make_dataclass("ShotInput", ["cues", "frame_of", "sounds"], frozen=True, slots=True)
Sounds = make_dataclass("Sounds", ["drum_pcm", "click_pcm", "rate"], frozen=True, slots=True)
RenderKey = make_dataclass("RenderKey", ["song_id", "bpm", "rate"], frozen=True, slots=True)

LEVEL_VELOCITY = {"ghost": 35, "normal": 85, "accent": 120}
SETTLE_MARGIN = 0.03
CACHED_RENDERS = 2


def velocity_gain(velocity):
    return (velocity / 127) ** 1.5


def open_tracker(engine):
    clock_line = None
    mark = None

    def expect_play():
        nonlocal mark
        mark = engine.segments[-1] if engine.segments else None

    def started():
        if not engine.segments:
            return False
        latest = engine.segments[-1]
        return latest is not mark and latest.rolling

    def update():
        nonlocal clock_line
        rate = engine.rate()
        if clock_line and clock_line.rate != rate:
            clock_line = None
        readings = engine.readings
        fresh = []
        for i in range(len(readings) - 1, -1, -1):
            reading = readings[i]
            if clock_line and reading.frame <= clock_line.frame:
                break
            fresh.append(reading)
        for reading in reversed(fresh):
            if clock_line is None:
                clock_line = ClockLine(reading.frame, reading.moment, rate)
            else:
                clock_line = adapt(clock_line, reading)

    def run_at(moment):
        if clock_line is None:
            return 0.0
        return run_seconds(ClockView(clock_line, list(engine.segments)), moment)

    return Tracker(expect_play, started, update, run_at)


def buses_for(audio_settings, *, listening):
    buses = audio_settings.buses
    drums_on = audio_settings.song_drums_on or listening
    return replace(
        buses,
        backing=buses.backing if audio_settings.backing_on else 0.0,
        drums=buses.drums if drums_on else 0.0,
        click=buses.click if audio_settings.metronome_on else 0.0,
        count=buses.click,
    )


def shots_of(shot_input):
    sounds = shot_input.sounds
    for cue in shot_input.cues:
        frame = shot_input.frame_of(cue.tick)
        if cue.bus == "drums":
            pcm = sounds.drum_pcm(DrumRequest(cue.drum, sounds.rate))
            yield Shot(frame, pcm, velocity_gain(LEVEL_VELOCITY[cue.level]), cue.bus)
        else:
            pcm = sounds.click_pcm(ClickRequest(cue.accented, sounds.rate))
            yield Shot(frame, pcm, 1.0, cue.bus)


def open_player(player_setup):
    engine = player_setup.engine
    loaded = player_setup.loaded_song
    details = loaded.details
    current = practice.new_practice(player_setup.practice_options)
    tracker = open_tracker(engine)
    renders = {}
    requested = None
    sent_at = None
    problem = None

    def key_of(bpm):
        return RenderKey(details.id, bpm, engine.rate())

    def song_length():
        return bar_end(loaded.chart.bars[-1])

    def request_render(bpm):
        nonlocal requested
        key = key_of(bpm)
        if key in renders or requested == key:
            return
        requested = key
        backing_request = BackingRequest(
            song_id=details.id,
            bpm=bpm,
            song_bpm=loaded.chart.bpm,
            rate=engine.rate(),
            backing_notes=loaded.source.backing_notes,
            audio_path=loaded.audio_path,
            length=song_length(),
        )

        def run(should_stop):
            return player_setup.render(backing_request, should_stop=should_stop)

        player_setup.worker.submit(Job("backing", key, run))

    def collect_renders():
        nonlocal requested, problem
        for result in player_setup.worker.results():
            if result.kind != "backing" or result.id.song_id != details.id:
                continue
            problem = result.value.problem
            renders[result.id] = result.value.value
            if requested == result.id:
                requested = None
            while len(renders) > CACHED_RENDERS:
                del renders[next(iter(renders))]

    def origin_for(bpm):
        if loaded.audio_path is None:
            return 0
        return round(details.audio_offset * engine.rate() * loaded.chart.bpm / bpm)

    def apply_audio():
        mode = current.run_plan.mode if current.run_plan else current.mode
        buses = buses_for(player_setup.audio_settings(), listening=mode == "listen")
        engine.send(SetBuses(buses))

    def start_engine(start_engine_command):
        nonlocal sent_at
        run_plan, start_at = start_engine_command.run_plan, start_engine_command.start_at
        rate = run_plan.rate
        sounds = Sounds(player_setup.drum_pcm, player_setup.click_pcm, rate)
        timeline_input = TimelineInput(run_plan, start_at)

        def frame_of(tick):
            return frames_of(run_plan, tick)

        lead = shots_of(ShotInput(lead_cues(timeline_input), frame_of, sounds))
        cues = [*click_cues(run_plan), *drum_cues(run_plan)]
        pcm = renders.get(key_of(run_plan.bpm))
        backing = Backing(pcm, origin_for(run_plan.bpm)) if pcm else None
        apply_audio()
        tracker.expect_play()
        sent_at = timeline(timeline_input)
        engine.send(
            Play(
                sent_at, backing, list(lead), list(shots_of(ShotInput(cues, frame_of, sounds)))
            )
        )

    def perform(advance):
        nonlocal current
        current = advance.practice
        for command in advance.commands:
            match command:
                case Prepare():
                    request_render(command.bpm)
                case StartEngine():
                    start_engine(command)
                case HaltEngine():
                    engine.send(Halt())
        for save in advance.saves:
            match save:
                case SaveRun():
                    player_setup.save_run(save.practice)
                case SavePracticeTime():
                    player_setup.save_time(save.seconds)

    def hit_of(stroke):
        at = tracker.run_at(stroke.moment - player_setup.calibration(stroke.source))
        return Hit(
            at, stroke.drum, stroke.velocity, player_setup.level_of(stroke), stroke.moment
        )

    def engine_position():
        if current.phase not in practice.RUNNING or current.run_plan.mode == "wait":
            return current.run_at
        if not tracker.started():
            return current.start_at - sent_at.lead / engine.rate()
        return tracker.run_at(engine.now())

    def prepare_next_step():
        trainer = current.trainer
        if trainer and current.phase == "playing":
            following = trainer.tempos[min(trainer.step_index + 1, len(trainer.tempos) - 1)]
            if key_of(current.bpm) in renders:
                request_render(following)

    def settle():
        latest = max(player_setup.calibration(s) for s in ("keyboard", "midi"))
        return max(0.0, latest) + SETTLE_MARGIN

    def frame(strokes, *, elapsed):
        collect_renders()
        tracker.update()
        frame_input = FrameInput(
            run_at=engine_position(),
            elapsed=elapsed,
            settle=settle(),
            hits=[hit_of(stroke) for stroke in strokes],
            backing_ready=current.phase == "preparing" and key_of(current.bpm) in renders,
            lost_device=player_setup.lost_device(),
        )
        if current.phase == "preparing" and not frame_input.backing_ready:
            request_render(current.bpm)
        perform(practice.advance(current, frame_input))
        prepare_next_step()
        return state()

    def state():
        run_plan = current.run_plan
        if run_plan is None:
            tick = practice.resume_tick(current)
            return PlayerState(current, Place(0, tick), None, 0.0, problem)
        beat = None
        if current.phase in practice.RUNNING and run_plan.mode != "wait":
            beat = count_in_beat(CountInInput(run_plan, current.start_at, current.run_at))
        place = place_at(run_plan, max(current.run_at, current.start_at))
        return PlayerState(current, place, beat, current.run_at, problem)

    def act(press, *arguments):
        perform(press(current, *arguments))
        if current.phase == "stopped":
            request_render(current.bpm)

    def set_options(practice_options):
        nonlocal current
        perform(practice.ended(current))
        current = replace(current, options=practice_options)
        renders.clear()

    def set_details(changed):
        nonlocal details
        details = changed
        if current.phase in practice.RUNNING and loaded.audio_path:
            engine.send(Shift(origin_for(current.bpm)))

    def close():
        perform(practice.ended(current))

    request_render(current.bpm)
    return Player(
        state=state,
        frame=frame,
        play=lambda: act(practice.press_play),
        restart=lambda: act(practice.press_restart),
        choose_bar=lambda bar_index: act(practice.choose_bar, bar_index),
        set_tempo=lambda bpm: act(practice.set_tempo, bpm),
        set_loop=lambda bar_range: act(practice.set_loop, bar_range),
        set_mode=lambda mode: act(practice.set_mode, mode),
        start_trainer=lambda setup: act(practice.start_trainer, setup),
        stop_trainer=lambda: act(practice.stop_trainer),
        set_options=set_options,
        apply_audio=apply_audio,
        set_details=set_details,
        close=close,
    )


def open_free_player(free_player_setup):
    engine = free_player_setup.engine
    current = free_play.FreePlay(free_player_setup.free_setup)
    tracker = open_tracker(engine)
    lead_seconds = 0.0

    def apply_audio():
        buses = buses_for(free_player_setup.audio_settings(), listening=False)
        engine.send(SetBuses(buses))

    def start_clicks(start):
        nonlocal lead_seconds
        setup = current.setup
        sounds = Sounds(None, free_player_setup.click_pcm, setup.rate)
        lead_seconds = start.timeline.lead / setup.rate

        def frame_of(tick):
            return round(seconds_at(tick, setup.bpm) * setup.rate)

        lead = list(shots_of(ShotInput(start.lead_cues, frame_of, sounds)))
        shots = list(shots_of(ShotInput(start.cues, frame_of, sounds)))
        apply_audio()
        tracker.expect_play()
        engine.send(Play(start.timeline, None, lead, shots))

    def perform(advance):
        nonlocal current
        current = advance.free_play
        for command in advance.commands:
            match command:
                case free_play.StartClicks():
                    start_clicks(command)
                case HaltEngine():
                    engine.send(Halt())
        for save in advance.saves:
            match save:
                case free_play.SaveFree():
                    free_player_setup.save_free(save.free_play)
                case SavePracticeTime():
                    free_player_setup.save_time(save.seconds)

    def hit_of(stroke):
        at = tracker.run_at(stroke.moment - free_player_setup.calibration(stroke.source))
        return Hit(at, stroke.drum, stroke.velocity, None, stroke.moment)

    def frame(strokes, *, elapsed):
        tracker.update()
        if current.phase != "playing":
            return current
        running = tracker.started()
        frame_input = FrameInput(
            run_at=tracker.run_at(engine.now()) if running else -lead_seconds,
            elapsed=elapsed,
            settle=0.0,
            hits=[hit_of(stroke) for stroke in strokes] if running else [],
            backing_ready=True,
            lost_device=free_player_setup.lost_device(),
        )
        perform(free_play.advance_free(current, frame_input))
        return current

    def configure(free_setup):
        nonlocal current
        perform(free_play.stop_free(current))
        current = free_play.FreePlay(free_setup)

    return FreePlayer(
        state=lambda: current,
        frame=frame,
        play=lambda: perform(free_play.press_play(current)),
        stop=lambda: perform(free_play.stop_free(current)),
        configure=configure,
        apply_audio=apply_audio,
        close=lambda: perform(free_play.stop_free(current)),
    )
