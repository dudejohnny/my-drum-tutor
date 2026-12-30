from dataclasses import replace
from operator import attrgetter

from src.chart.model import BarRange
from src.chart.timing import seconds_at
from src.judging import listening, timed, trainer, waiting
from src.judging.model import STRICTNESS, JudgeSetup
from src.judging.score import pass_summary, stored_grades, summarise
from src.session.model import (
    Advance,
    HaltEngine,
    PassScore,
    Practice,
    Prepare,
    RunPlan,
    SavePracticeTime,
    SaveRun,
    StartEngine,
    TempoLimits,
    TimelineInput,
)
from src.session.plan import (
    bar_position,
    lead_seconds,
    pass_of,
    pass_seconds,
    period,
    place_at,
    start_bar_of,
    targets_for_pass,
)
from src.store.model import RunRecord

JUDGES = {"play": timed, "listen": listening, "wait": waiting}
RUNNING = {"count_in", "playing"}
SPEED_MIN, SPEED_MAX = 0.25, 2.0
NEXT_PASS_AHEAD = 0.25
SAVE_EVERY = 30.0
EARLY_SECONDS_TICKS = 24


def new_practice(practice_options):
    return Practice(practice_options, "stopped", practice_options.chart.bpm)


def tempo_limits(chart):
    return TempoLimits(round(chart.bpm * SPEED_MIN), round(chart.bpm * SPEED_MAX))


def clamped_bpm(chart, bpm):
    if bpm == chart.bpm:
        return chart.bpm
    limits = tempo_limits(chart)
    return min(max(bpm, limits.low), limits.high)


def whole_range(practice):
    return BarRange(0, len(practice.options.chart.bars) - 1)


def plan_for(practice):
    options = practice.options
    looping = practice.loop is not None and practice.trainer is None
    waits = practice.mode == "wait"
    if practice.loop:
        bar_range, start_bar = practice.loop, practice.loop.first
    else:
        bar_range, start_bar = whole_range(practice), practice.start_bar
    count_in = 1 if practice.trainer else options.count_in
    return RunPlan(
        chart=options.chart,
        bar_range=bar_range,
        bpm=practice.bpm,
        start_bar=start_bar,
        loops=looping,
        gap_bars=int(looping and options.loop_count_in and not waits),
        count_in=0 if waits else count_in,
        mode=practice.mode,
        rate=options.rate,
    )


def judge_of(practice):
    return JUDGES[practice.run_plan.mode]


def windows_of(practice):
    return STRICTNESS[practice.options.strictness]


def stopped(practice):
    return replace(
        practice,
        phase="stopped",
        run_plan=None,
        judging=None,
        run_at=0.0,
        start_at=0.0,
        passes=(),
        hits=(),
        message=None,
    )


def time_saves(practice):
    if practice.played_seconds > 0:
        yield SavePracticeTime(practice.played_seconds)


def ended(practice):
    running = practice.phase in RUNNING
    commands = (HaltEngine(),) if running else ()
    saves = tuple(time_saves(practice))
    return Advance(replace(stopped(practice), played_seconds=0.0), commands, saves)


def preparing(practice):
    run_plan = plan_for(replace(practice, judging=None))
    start_at = bar_position(run_plan, run_plan.start_bar)
    ready = replace(
        stopped(practice),
        phase="preparing",
        run_plan=run_plan,
        run_at=start_at,
        start_at=start_at,
    )
    if run_plan.mode == "wait":
        return Advance(replace(ready, phase="playing", judging=first_judging(ready)))
    return Advance(ready, (Prepare(run_plan.bpm),))


def first_judging(practice):
    run_plan = practice.run_plan
    pass_index = pass_of(run_plan, practice.start_at)
    targets = [
        target
        for target in targets_for_pass(run_plan, pass_index)
        if target.at >= practice.start_at - early_slack(run_plan)
    ]
    setup = JudgeSetup(targets, windows_of(practice), practice.options.grades_dynamics)
    return JUDGES[run_plan.mode].start(setup)


def early_slack(run_plan):
    return seconds_at(EARLY_SECONDS_TICKS, run_plan.bpm)


def interrupted_at(practice):
    run_plan = practice.run_plan
    if practice.phase == "count_in" or practice.run_at <= practice.start_at:
        return practice.start_at
    pass_index = pass_of(run_plan, practice.run_at)
    offset = pass_index * period(run_plan) if run_plan.loops else 0.0
    if run_plan.loops and practice.run_at - offset >= pass_seconds(run_plan):
        return offset + period(run_plan)
    bar = start_bar_of(run_plan, practice.run_at)
    return max(practice.start_at, offset + bar_position(run_plan, bar.index))


def paused(practice, message):
    at = interrupted_at(practice)
    since = at - early_slack(practice.run_plan)
    judging = judge_of(practice).rewind(practice.judging, since)
    changed = replace(
        practice,
        phase="paused",
        judging=judging,
        run_at=at,
        start_at=at,
        hits=tuple(hit for hit in practice.hits if hit.at < since),
        played_seconds=0.0,
        message=message,
    )
    return Advance(changed, (HaltEngine(),), tuple(time_saves(practice)))


def resumed(practice):
    if practice.run_plan.mode == "wait":
        return Advance(replace(practice, phase="playing", message=None))
    run_plan = replace(practice.run_plan, count_in=1)
    changed = replace(
        practice, phase="count_in", run_plan=run_plan, run_at=practice.start_at, message=None
    )
    return Advance(changed, (StartEngine(run_plan, practice.start_at),))


def press_play(practice):
    if practice.phase in RUNNING:
        return paused(practice, None)
    if practice.phase == "paused":
        return resumed(practice)
    if practice.phase == "preparing":
        return Advance(stopped(practice))
    return preparing(practice)


def press_restart(practice):
    running = practice.phase in RUNNING | {"preparing"}
    end = ended(replace(practice, start_bar=0))
    if not running:
        return end
    again = preparing(end.practice)
    return Advance(again.practice, end.commands + again.commands, end.saves)


def choose_bar(practice, bar_index):
    if practice.phase in RUNNING:
        return Advance(practice)
    return ended(replace(practice, start_bar=bar_index))


def set_tempo(practice, bpm):
    bpm = clamped_bpm(practice.options.chart, bpm)
    if practice.phase in RUNNING or bpm == practice.bpm:
        return Advance(practice)
    return ended(replace(practice, bpm=bpm, trainer=None))


def set_loop(practice, bar_range):
    if practice.phase in RUNNING:
        return Advance(practice)
    start_bar = bar_range.first if bar_range else 0
    return ended(replace(practice, loop=bar_range, start_bar=start_bar))


def set_mode(practice, mode):
    if practice.phase in RUNNING or mode == practice.mode:
        return Advance(practice)
    return ended(replace(practice, mode=mode, trainer=None))


def start_trainer(practice, trainer_setup):
    end = ended(practice)
    state = trainer.begin(trainer_setup)
    ready = replace(end.practice, trainer=state, bpm=state.tempos[0], mode="play")
    again = preparing(ready)
    return Advance(again.practice, end.commands + again.commands, end.saves)


def stop_trainer(practice):
    return ended(replace(practice, trainer=None))


def saved_run(practice):
    run_plan = practice.run_plan
    return (
        run_plan.mode == "play"
        and not run_plan.loops
        and run_plan.bar_range == whole_range(practice)
    )


def judged_hits(practice, hits):
    run_plan, judging = practice.run_plan, practice.judging
    windows = windows_of(practice)
    kept = []
    for hit in sorted(hits, key=attrgetter("at")):
        if run_plan.mode == "wait":
            hit = replace(hit, at=practice.run_at)
        elif hit.at < practice.start_at - windows.late or ignored_in_gap(practice, hit):
            continue
        judging = judge_of(practice).on_hit(judging, hit)
        kept.append(hit)
    return replace(practice, judging=judging, hits=practice.hits + tuple(kept))


def ignored_in_gap(practice, hit):
    run_plan = practice.run_plan
    if not run_plan.gap_bars:
        return False
    late = windows_of(practice).late
    inside = hit.at % period(run_plan)
    if inside <= pass_seconds(run_plan):
        return False
    return not any(abs(g.target.at - hit.at) <= late for g in practice.judging.grades)


def latest_pass(practice):
    grades = practice.judging.grades
    last = grades[-1].target.pass_index if grades else 0
    done = practice.passes[-1].pass_index + 1 if practice.passes else 0
    return max(last, done)


def with_next_pass(practice):
    run_plan = practice.run_plan
    if not run_plan.loops:
        return practice
    latest = latest_pass(practice)
    end = latest * period(run_plan) + pass_seconds(run_plan)
    if practice.run_at < end - windows_of(practice).late - NEXT_PASS_AHEAD:
        return practice
    targets = targets_for_pass(run_plan, latest + 1)
    if not targets:
        return practice
    judging = judge_of(practice).extend(practice.judging, targets)
    return replace(practice, judging=judging)


def pass_end(practice, pass_index):
    run_plan = practice.run_plan
    offset = pass_index * period(run_plan) if run_plan.loops else 0.0
    last = max(
        (g.target.at for g in practice.judging.grades if g.target.pass_index == pass_index),
        default=0.0,
    )
    return max(offset + pass_seconds(run_plan), last + windows_of(practice).late)


def is_final(practice, pass_index, judged_until):
    if practice.run_plan.mode == "wait":
        grades = practice.judging.grades
        open_notes = any(
            g.state == "waiting" and g.target.pass_index == pass_index for g in grades
        )
        offset = pass_index * period(practice.run_plan) if practice.run_plan.loops else 0.0
        return not open_notes and practice.run_at >= offset + pass_seconds(practice.run_plan)
    return judged_until > pass_end(practice, pass_index)


def with_passes(practice, judged_until):
    pass_index = practice.passes[-1].pass_index + 1 if practice.passes else None
    if pass_index is None:
        pass_index = pass_of(practice.run_plan, practice.start_at)
    if not is_final(practice, pass_index, judged_until):
        return practice
    score = pass_summary(practice.judging, pass_index).score
    return replace(practice, passes=(*practice.passes, PassScore(pass_index, score)))


def finished_trainer(practice):
    state = trainer.after_pass(practice.trainer, practice.passes[-1].score)
    return replace(practice, trainer=state)


def finished(practice):
    saves = [*time_saves(practice)]
    if saved_run(practice):
        saves.append(SaveRun(practice))
    done = replace(practice, phase="finished", played_seconds=0.0)
    commands = () if practice.run_plan.mode == "wait" else (HaltEngine(),)
    if practice.trainer is None:
        return Advance(done, commands, tuple(saves))
    done = finished_trainer(done)
    if done.trainer.done:
        return Advance(done, commands, tuple(saves))
    again = preparing(replace(done, bpm=done.trainer.tempos[done.trainer.step_index]))
    return Advance(again.practice, commands + again.commands, tuple(saves))


def moved(practice, frame_input):
    if practice.run_plan.mode != "wait":
        return replace(practice, run_at=frame_input.run_at)
    limit = waiting.hold_at(practice.judging)
    if not practice.run_plan.loops:
        limit = min(limit, pass_seconds(practice.run_plan))
    run_at = min(practice.run_at + frame_input.elapsed, limit)
    return replace(practice, run_at=max(run_at, practice.run_at))


def running_frame(practice, frame_input):
    if frame_input.lost_device:
        return paused(practice, frame_input.lost_device)
    practice = moved(practice, frame_input)
    practice = replace(practice, played_seconds=practice.played_seconds + frame_input.elapsed)
    if practice.phase == "count_in" and practice.run_at >= practice.start_at:
        practice = replace(practice, phase="playing")
    saves = ()
    if practice.played_seconds >= SAVE_EVERY:
        saves = (SavePracticeTime(practice.played_seconds),)
        practice = replace(practice, played_seconds=0.0)
    practice = judged_hits(with_next_pass(practice), frame_input.hits)
    judged_until = practice.run_at - frame_input.settle
    if practice.run_plan.mode != "wait":
        judging = judge_of(practice).on_time(practice.judging, judged_until)
        practice = replace(practice, judging=judging)
    practice = with_passes(practice, judged_until)
    if not practice.run_plan.loops and practice.passes:
        end = finished(practice)
        return Advance(end.practice, end.commands, saves + end.saves)
    return Advance(practice, (), saves)


def advance(practice, frame_input):
    if practice.phase == "preparing":
        if not frame_input.backing_ready:
            return Advance(practice)
        lead = lead_seconds_of(practice)
        phase = "count_in" if lead else "playing"
        changed = replace(
            practice,
            phase=phase,
            run_at=practice.start_at - lead,
            judging=first_judging(practice),
        )
        return Advance(changed, (StartEngine(practice.run_plan, practice.start_at),))
    if practice.phase in RUNNING:
        return running_frame(practice, frame_input)
    return Advance(practice)


def lead_seconds_of(practice):
    return lead_seconds(TimelineInput(practice.run_plan, practice.start_at))


def resume_tick(practice):
    if practice.run_plan is None:
        chart = practice.options.chart
        first = practice.loop.first if practice.loop else practice.start_bar
        return chart.bars[first].start
    return place_at(practice.run_plan, max(practice.run_at, practice.start_at)).tick


def run_record(record_request):
    practice = record_request.practice
    run_plan = practice.run_plan
    summary = summarise(practice.judging)
    return RunRecord(
        id=None,
        user_id=record_request.user_id,
        song_id=record_request.song_id,
        started_at=record_request.started_at,
        bpm=run_plan.bpm,
        song_bpm=run_plan.chart.bpm,
        first_bar=run_plan.start_bar,
        whole=run_plan.start_bar == 0,
        strictness=practice.options.strictness,
        source=record_request.source,
        device=record_request.device,
        score=summary.score,
        summary=summary,
        grades=stored_grades(practice.judging),
        hits=list(practice.hits),
    )
