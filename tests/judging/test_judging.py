from datetime import date

import pytest

from src.chart.model import Bar, Note
from src.judging import calibration, grid, listening, score, timed, trainer, waiting
from src.judging.model import (
    STRICTNESS,
    GridSetup,
    Hit,
    JudgeSetup,
    Target,
)
from src.stats import calendar
from src.store.model import PracticeDay


def target(at, drum="snare", level="normal", ornament="none", span=0.0, pass_index=0):
    return Target(f"{at}:{drum}", pass_index, at, drum, level, ornament, span)


def hit(at, drum="snare", level=None, velocity=80):
    return Hit(at, drum, velocity, level, at)


def start(targets, *, strictness="standard", dynamics=True, judge=timed):
    return judge.start(JudgeSetup(targets, STRICTNESS[strictness], dynamics))


def play(judging, *hits, judge=timed):
    for each in hits:
        judging = judge.on_hit(judging, each)
    return judging


def states(judging):
    return [grade.state for grade in judging.grades]


@pytest.mark.parametrize("strictness", ["relaxed", "standard", "strict"])
def test_window_edges(strictness):
    windows = STRICTNESS[strictness]
    for offset, state in [
        (windows.on_time - 0.001, "on_time"),
        (-windows.on_time - 0.001, "early"),
        (windows.on_time + 0.001, "late"),
        (-windows.late + 0.001, "early"),
    ]:
        judging = play(start([target(1.0)], strictness=strictness), hit(1.0 + offset))
        assert states(judging) == [state], offset
    outside = play(start([target(1.0)], strictness=strictness), hit(1.001 + windows.late))
    assert states(outside) == ["waiting"] and len(outside.extras) == 1


def test_chords_ties_extras_and_wrong_drum():
    judging = start([target(1.0), target(1.0, "kick"), target(1.2)])
    judging = play(judging, hit(1.0, "kick"), hit(1.09), hit(1.0, "crash"))
    assert [(g.target.drum, g.state) for g in judging.grades] == [
        ("snare", "late"),
        ("kick", "on_time"),
        ("snare", "waiting"),
    ]
    assert [e.drum for e in judging.extras] == ["crash"]
    tied = play(start([target(1.25), target(1.0)]), hit(1.125))
    assert states(tied) == ["late", "waiting"]


def test_dynamics_only_on_time_and_only_with_a_level():
    targets = [target(1.0, level="accent"), target(2.0, level="ghost")]
    judging = play(start(targets), hit(1.0, level="normal"), hit(2.0, level="accent"))
    assert states(judging) == ["soft", "loud"]
    assert states(play(start(targets), hit(1.0))) == ["on_time", "waiting"]
    late = play(start(targets), hit(1.1, level="normal"))
    assert states(late)[0] == "late"


def test_a_flam_played_as_a_flam_scores_full():
    targets = [target(1.0, ornament="flam", span=0.03), target(1.125)]
    judging = play(start(targets), hit(0.96), hit(1.0), hit(1.125))
    assert states(judging) == ["on_time", "on_time"] and not judging.extras
    assert score.summarise(judging).score == 100


def test_extra_hits_during_a_roll_are_free():
    judging = start([target(1.0, ornament="roll", span=0.5)])
    judging = play(judging, *[hit(1.0 + i * 0.08) for i in range(7)])
    assert states(judging) == ["on_time"] and not judging.extras


def test_notes_expire_after_their_late_window():
    judging = start([target(1.0), target(2.0)])
    assert timed.on_time(judging, 1.13) is judging
    judging = timed.on_time(judging, 1.141)
    assert states(judging) == ["missed", "waiting"]


def test_listening_marks_only_hit_early_and_late():
    targets = [target(float(i), level="accent") for i in range(1, 6)]
    judging = start(targets, judge=listening)
    hits = [hit(1.0, level="ghost"), hit(1.9), hit(3.1), hit(3.5, "crash"), hit(4.5)]
    judging = listening.on_time(play(judging, *hits, judge=listening), 20.0)
    assert states(judging) == ["on_time", "early", "late", "waiting", "waiting"]
    found = score.summarise(judging)
    assert found.counts == score.Counts(on_time=1, early=1, late=1)
    assert found.score == pytest.approx(100 * 2 / 3)


def test_score_formula_counts_streak_and_stars():
    targets = [target(float(i)) for i in range(1, 11)]
    judging = play(start(targets), *[hit(float(i)) for i in range(1, 9)], hit(9.1))
    judging = timed.on_time(play(judging, hit(9.5, "kick")), 20.0)
    found = score.summarise(judging)
    assert found.counts == score.Counts(on_time=8, late=1, missed=1, extra=1)
    assert found.score == pytest.approx(100 * (8 + 0.5 - 0.2) / 10)
    assert (found.stars, found.best_streak) == (2, 8)
    assert found.mean_offset == pytest.approx(0.1 / 9)
    assert score.summarise(start([])).score == 0
    assert score.accuracy(start(targets)) is None


def test_loop_seam_early_and_late_hits_find_their_pass():
    judging = start([target(0.0), target(1.5)])
    judging = timed.extend(judging, [target(2.0, pass_index=1), target(3.5, pass_index=1)])
    judging = play(judging, hit(0.0), hit(1.55), hit(1.97))
    assert [(g.target.pass_index, g.state) for g in judging.grades] == [
        (0, "on_time"),
        (0, "late"),
        (1, "on_time"),
        (1, "waiting"),
    ]
    assert score.pass_summary(judging, 0).score == 75
    judging = timed.extend(judging, [target(4.0, pass_index=2)])
    assert {g.target.pass_index for g in judging.grades} == {1, 2}


def test_rewind_clears_grades_and_extras_from_a_time():
    judging = play(start([target(1.0), target(2.0)]), hit(1.0), hit(2.0), hit(2.5, "kick"))
    rewound = timed.rewind(judging, 1.5)
    assert states(rewound) == ["on_time", "waiting"] and not rewound.extras
    assert timed.rewind(rewound, 1.5) is rewound


def test_waiting_holds_at_the_open_chord():
    targets = [target(1.0), target(1.0, "kick"), target(2.0)]
    judging = start(targets, judge=waiting)
    assert waiting.hold_at(judging) == 1.0
    judging = play(judging, hit(1.0, "crash"), hit(0.95, "kick"), judge=waiting)
    assert waiting.hold_at(judging) == 1.0 and len(judging.extras) == 1
    judging = play(judging, hit(1.0), judge=waiting)
    assert waiting.hold_at(judging) == 2.0
    assert waiting.on_time(judging, 100.0) is judging
    assert len(play(judging, hit(1.0), judge=waiting).extras) == 2


def test_grid_grades_against_the_nearest_point():
    judging = grid.start(GridSetup(0.5, STRICTNESS["standard"]))
    judging = play(judging, hit(0.51), hit(0.93), hit(1.6), judge=grid)
    assert states(judging) == ["on_time", "early", "late"]
    assert [round(g.offset, 2) for g in judging.grades] == [0.01, -0.07, 0.1]
    assert states(grid.rewind(judging, 1.0)) == ["on_time", "early"]


def test_breakdowns_by_drum_bar_and_offset():
    bars = [Bar(0, 0, 3840, 4, 4), Bar(1, 3840, 3840, 4, 4)]
    notes = [Note(f"{t}.0:snare", t, "snare", "normal", None, "none", 0) for t in [1, 3900]]
    judging = play(start([target(1.0), target(3900.0)]), hit(1.05))
    judging = timed.on_time(judging, 5000.0)
    found = score.bar_scores(score.BarInput(judging, notes, bars))
    assert [(b.bar_index, b.score, b.early_late, b.missed) for b in found] == [
        (0, 50, 1, 0),
        (1, 0, 0, 1),
    ]
    assert [(d.drum, d.count, d.score) for d in score.drum_scores(judging)] == [
        ("snare", 2, 25)
    ]
    histogram = score.offset_histogram(judging)
    assert len(histogram) == 28 and sum(histogram) == 1 and histogram[19] == 1


def test_stored_grades_restore_the_same_summary():
    judging = play(start([target(1.0), target(2.0)]), hit(1.0), hit(1.5, "kick"), hit(2.1))
    restored = score.restored_judging(score.stored_grades(judging), judging.setup)
    assert score.summarise(restored) == score.summarise(judging)


def setup(**changes):
    values = {
        "song_bpm": 120,
        "start_bpm": 90,
        "end_bpm": 101,
        "step": 4,
        "step_unit": "bpm",
        "success_score": 90,
        "needed": 2,
    }
    return trainer.TrainerSetup(**(values | changes))


def test_trainer_steps_up_after_successes_in_a_row_and_ends_on_the_end_tempo():
    assert trainer.tempos(setup()) == [90, 94, 98, 101]
    assert trainer.tempos(setup(step=5, step_unit="percent", end_bpm=102)) == [90, 96, 102]
    assert trainer.tempos(setup(start_bpm=101)) == [101]
    state = trainer.begin(setup(end_bpm=94))
    for value, expected in [(95, (0, 1)), (50, (0, 0)), (90, (0, 1)), (99, (1, 0))]:
        state = trainer.after_pass(state, value)
        assert (state.step_index, state.successes) == expected
    state = trainer.after_pass(trainer.after_pass(state, 100), 100)
    assert state.done and trainer.after_pass(state, 0) is state


def test_calibration_median_and_velocity_ranges():
    judging = grid.start(GridSetup(0.6, STRICTNESS["standard"]))
    judging = play(judging, hit(0.63), hit(1.24), hit(1.85), judge=grid)
    assert calibration.median_offset(judging) == pytest.approx(0.04)
    found = calibration.velocity_ranges(
        calibration.VelocitySamples([20, 30], [70, 80], [115, 125])
    )
    assert (found.value.ghost_max, found.value.accent_min) == (50, 98)
    empty = calibration.velocity_ranges(calibration.VelocitySamples([], [1], [2]))
    assert empty.problem == calibration.NEED_HITS
    flat = calibration.velocity_ranges(calibration.VelocitySamples([80], [80], [80]))
    assert flat.problem == calibration.NOT_APART


def test_calendar_month_and_series():
    days = [PracticeDay("2026-12-30", 600.0)]
    month = calendar.month_days(calendar.CalendarInput(2026, 12, days))
    assert len(month) % 7 == 0 and sum(d.seconds for d in month) == 600
    series = calendar.day_series(calendar.SeriesInput(date(2026, 12, 31), 30, days))
    assert len(series) == 30 and series[-2].seconds == 600
