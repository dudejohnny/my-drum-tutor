from dataclasses import replace
from math import inf

import pytest

from src.chart.model import BarRange
from src.judging.model import STRICTNESS, Hit
from src.judging.trainer import TrainerSetup
from src.session import free_play, plan, practice
from src.session.model import (
    CountInInput,
    FrameInput,
    HaltEngine,
    PracticeOptions,
    Prepare,
    RecordRequest,
    SavePracticeTime,
    SaveRun,
    StartEngine,
    TimelineInput,
)
from tests.support.songs import quarter_song


def fresh(*, bars=2, **options):
    chart = quarter_song(bars=bars).chart
    return practice.new_practice(PracticeOptions(chart, 48000, **options))


def frame(state, run_at, *hits, ready=True, lost=None, elapsed=0.0, settle=0.03):
    frame_input = FrameInput(
        run_at=run_at,
        elapsed=elapsed,
        settle=settle,
        hits=list(hits),
        backing_ready=ready,
        lost_device=lost,
    )
    return practice.advance(state, frame_input)


def hit(at, drum, level=None):
    return Hit(at, drum, 80, level, at)


def drum_at(at):
    return "snare" if round(at / 0.5) % 2 else "kick"


def started(**options):
    state = practice.press_play(fresh(**options)).practice
    return frame(state, 0.0).practice


def perfect(state, *, start=0.0, end=4.0, offset=0.0):
    saves = []
    at = start
    while state.phase in ("count_in", "playing") and at < end + 0.5:
        hits = [hit(at + offset, drum_at(at))] if at % 0.5 == 0 and 0 <= at < end else []
        advance = frame(state, at + offset + 0.0, *hits, elapsed=0.125)
        state, saves = advance.practice, saves + list(advance.saves)
        at += 0.125
    return state, saves


def test_play_prepares_counts_in_plays_and_finishes():
    begun = practice.press_play(fresh())
    assert begun.practice.phase == "preparing" and begun.commands == (Prepare(120.0),)
    assert frame(begun.practice, 0.0, ready=False).practice.phase == "preparing"
    counting = frame(begun.practice, 0.0)
    assert counting.practice.phase == "count_in" and counting.practice.run_at == -2.0
    assert isinstance(counting.commands[0], StartEngine)
    assert frame(counting.practice, -1.0).practice.phase == "count_in"
    playing = frame(counting.practice, 0.1).practice
    assert playing.phase == "playing"
    done, saves = perfect(playing)
    assert done.phase == "finished" and done.passes[0].score == 100
    assert [type(save) for save in saves] == [SavePracticeTime, SaveRun]
    assert practice.press_play(done).practice.phase == "preparing"


def test_space_while_preparing_stops():
    preparing = practice.press_play(fresh()).practice
    assert practice.press_play(preparing).practice.phase == "stopped"


def test_the_run_record_holds_the_score_and_every_note():
    done, saves = perfect(started())
    record = practice.run_record(
        RecordRequest(
            practice=saves[-1].practice,
            user_id=1,
            song_id="s",
            source="midi",
            device="kit",
            started_at="now",
        )
    )
    assert (record.score, record.whole, record.first_bar) == (100, True, 0)
    assert len(record.grades) == 8 and len(record.hits) == 8


def test_pause_keeps_the_bar_clears_its_grades_and_resumes_with_a_count_in():
    state = started()
    for at in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]:
        state = frame(state, at, hit(at, drum_at(at)), elapsed=0.5).practice
    paused = practice.press_play(state)
    assert paused.practice.phase == "paused" and paused.practice.start_at == 2.0
    assert HaltEngine() in paused.commands
    assert [type(s) for s in paused.saves] == [SavePracticeTime]
    states = [g.state for g in paused.practice.judging.grades]
    assert states == ["on_time"] * 4 + ["waiting"] * 4
    assert len(paused.practice.hits) == 4
    resumed = practice.press_play(paused.practice)
    command = resumed.commands[0]
    assert (command.start_at, command.run_plan.count_in) == (2.0, 1)
    assert resumed.practice.phase == "count_in"
    assert frame(resumed.practice, 1.0).practice.judging is resumed.practice.judging


def test_pause_during_the_count_in_keeps_the_start():
    state = practice.press_play(started()).practice
    assert state.phase == "paused" and state.start_at == 0.0


def test_a_lost_device_pauses_with_its_message():
    advance = frame(started(), 0.7, lost="The kit was unplugged.")
    assert advance.practice.phase == "paused"
    assert advance.practice.message == "The kit was unplugged."


def test_restart_new_tempo_loop_and_bar_end_a_paused_run():
    paused = practice.press_play(started()).practice
    for change in [
        practice.set_tempo(paused, 100),
        practice.set_loop(paused, BarRange(1, 1)),
        practice.choose_bar(paused, 1),
        practice.press_restart(paused),
    ]:
        assert change.practice.phase == "stopped" and change.practice.judging is None
    restarted = practice.press_restart(started())
    assert restarted.practice.phase == "preparing"
    assert [type(c).__name__ for c in restarted.commands] == ["HaltEngine", "Prepare"]


def test_tempo_loop_and_bar_cannot_change_while_running():
    playing = started()
    assert practice.set_tempo(playing, 60).practice is playing
    assert practice.set_loop(playing, BarRange(0, 0)).practice is playing
    assert practice.choose_bar(playing, 1).practice is playing
    assert practice.set_mode(playing, "wait").practice is playing


@pytest.mark.parametrize(("asked", "got"), [(10, 30), (500, 240), (119, 119), (120.0, 120)])
def test_tempo_is_clamped_to_25_and_200_percent(asked, got):
    assert practice.set_tempo(fresh(), asked).practice.bpm == got


def test_a_run_from_a_later_bar_is_saved_but_not_whole():
    state = practice.choose_bar(fresh(), 1).practice
    state = frame(practice.press_play(state).practice, 0.0).practice
    assert state.start_at == 2.0 and state.run_at == 0.0
    assert [g.target.at for g in state.judging.grades] == [2.0, 2.5, 3.0, 3.5]
    done, saves = perfect(state, start=2.0)
    assert done.passes[0].score == 100 and isinstance(saves[-1], SaveRun)


def test_listen_and_loop_runs_are_not_saved():
    listening = practice.set_mode(fresh(), "listen").practice
    state = frame(practice.press_play(listening).practice, 0.0).practice
    done, saves = perfect(state)
    assert done.phase == "finished" and not any(isinstance(s, SaveRun) for s in saves)


def test_listening_without_playing_marks_nothing():
    state = practice.press_play(practice.set_mode(fresh(), "listen").practice).practice
    state = frame(state, 0.0).practice
    for at in [1.0, 2.0, 3.0, 5.0]:
        state = frame(state, at).practice
    assert state.phase == "finished" and state.passes
    assert {grade.state for grade in state.judging.grades} == {"waiting"}


def test_tapping_in_the_count_in_is_free():
    state = frame(started(), -1.0, hit(-1.0, "kick"), hit(-0.5, "snare")).practice
    assert not state.judging.extras and not state.hits


def test_a_late_hit_with_calibration_is_late_not_missed():
    state = started()
    state = frame(state, 0.15, settle=0.07).practice
    state = frame(state, 0.17, hit(0.12, "kick"), settle=0.07).practice
    assert state.judging.grades[0].state == "late"


def test_loop_passes_are_scored_one_by_one_and_resume_in_a_later_pass():
    state = practice.set_loop(fresh(), BarRange(1, 1)).practice
    state = frame(practice.press_play(state).practice, 0.0).practice
    assert state.run_plan.loops and state.start_at == 0.0
    at = 0.0
    while at < 4.6:
        hits = [hit(at, drum_at(at))] if at % 0.5 == 0 and at < 4.0 else []
        state = frame(state, at, *hits, elapsed=0.125).practice
        at += 0.125
    assert state.phase == "playing"
    assert [(p.pass_index, p.score) for p in state.passes] == [(0, 100), (1, 100)]
    state = frame(state, 7.0).practice
    paused = practice.press_play(state).practice
    assert paused.start_at == 6.0
    assert practice.press_play(paused).commands[0].start_at == 6.0


def test_a_count_in_between_passes_is_free_and_counted():
    state = practice.set_loop(fresh(loop_count_in=True), BarRange(0, 0)).practice
    state = frame(practice.press_play(state).practice, 0.0).practice
    run_plan = state.run_plan
    assert plan.period(run_plan) == 4.0
    state = frame(state, 3.0, hit(3.0, "kick")).practice
    assert not state.judging.extras
    beat = plan.count_in_beat(CountInInput(run_plan, 0.0, 2.6))
    assert (beat.number, beat.of) == (2, 4)
    assert plan.count_in_beat(CountInInput(run_plan, 0.0, 1.0)) is None
    assert plan.timeline(TimelineInput(run_plan, 0.0)).gap == 96000


def test_wait_mode_holds_at_each_note_and_starts_without_the_engine():
    state = practice.set_mode(fresh(), "wait").practice
    advance = practice.press_play(state)
    state = advance.practice
    assert state.phase == "playing" and advance.commands == ()
    for _ in range(10):
        state = frame(state, inf, elapsed=0.3).practice
    assert state.run_at == 0.0
    state = frame(state, 0.0, hit(0, "snare")).practice
    assert state.judging.extras[0].drum == "snare"
    for i in range(8):
        state = frame(state, 0.0, hit(0, drum_at(i * 0.5)), elapsed=0.6).practice
        state = frame(state, 0.0, elapsed=0.6).practice
    state = frame(state, 0.0, elapsed=2.0).practice
    assert state.phase == "finished"


def trainer_setup(**changes):
    values = {
        "song_bpm": 120,
        "start_bpm": 100,
        "end_bpm": 120,
        "step": 20,
        "step_unit": "bpm",
        "success_score": 90,
        "needed": 1,
    }
    return TrainerSetup(**(values | changes))


def run_pass(state, *, play):
    state = frame(state, 0.0).practice
    assert state.phase == "count_in" and state.run_plan.count_in == 1
    beat = 60 / state.bpm
    saves = []
    number = 0
    while state.phase in ("count_in", "playing"):
        at = number * beat
        hits = [hit(at, "snare" if number % 2 else "kick")] if play and number < 8 else []
        advance = frame(state, at, *hits)
        state, saves = advance.practice, saves + list(advance.saves)
        number += 1
    return state, saves


def test_the_trainer_stays_on_failure_and_steps_up_on_success():
    state = practice.start_trainer(fresh(), trainer_setup()).practice
    assert state.phase == "preparing" and state.bpm == 100
    state, saves = run_pass(state, play=False)
    assert (state.phase, state.bpm, state.trainer.successes) == ("preparing", 100, 0)
    assert any(isinstance(save, SaveRun) for save in saves)
    state, _ = run_pass(state, play=True)
    assert (state.phase, state.bpm) == ("preparing", 120)
    state, _ = run_pass(state, play=True)
    assert state.phase == "finished" and state.trainer.done


def test_trainer_passes_on_a_loop_are_not_saved():
    looped = practice.set_loop(fresh(), BarRange(0, 0)).practice
    state = practice.start_trainer(looped, trainer_setup()).practice
    assert not state.run_plan.loops
    _, saves = run_pass(state, play=False)
    assert not any(isinstance(save, SaveRun) for save in saves)
    assert practice.stop_trainer(state).practice.trainer is None


def test_practice_time_is_saved_every_thirty_seconds():
    advance = frame(started(), 0.1, elapsed=31.0)
    assert advance.saves == (SavePracticeTime(31.0),)


def free_setup(**changes):
    values = [100.0, 4, 4, "eighths", STRICTNESS["standard"], 48000]
    return replace(free_play.FreeSetup(*values), **changes)


def test_free_play_counts_every_hit_after_the_count_in_and_saves_on_stop():
    state = free_play.press_play(free_play.FreePlay(free_setup())).free_play
    assert state.run_at == pytest.approx(-2.4)
    frame_input = FrameInput(
        run_at=1.0,
        elapsed=3.4,
        settle=0.0,
        hits=[hit(-1.0, "snare"), hit(0.3, "snare"), hit(0.66, "snare")],
        backing_ready=True,
        lost_device=None,
    )
    state = free_play.advance_free(state, frame_input).free_play
    stats = free_play.stats_of(state)
    assert (stats.hit_count, stats.on_time_share) == (2, 0.5)
    stopped = free_play.press_play(state)
    assert [type(s).__name__ for s in stopped.saves] == ["SavePracticeTime", "SaveFree"]
    assert stopped.free_play.phase == "stopped"
    assert free_play.page_seconds(free_setup()) == pytest.approx(4.8)
