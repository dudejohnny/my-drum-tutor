from dataclasses import make_dataclass, replace
from statistics import fmean, pstdev

from src.audio.model import Cue, Timeline
from src.chart.model import TICKS, Bar
from src.chart.timing import beats, seconds_at
from src.judging import grid
from src.judging.model import GridSetup
from src.session.model import HaltEngine, SavePracticeTime

FreeSetup = make_dataclass(
    "FreeSetup",
    [
        "bpm",
        "numerator",
        "denominator",
        "grid",
        "windows",
        "rate",
        ("count_in", int, 1),
    ],
    frozen=True,
    slots=True,
)
FreePlay = make_dataclass(
    "FreePlay",
    [
        "setup",
        ("phase", str, "stopped"),
        ("judging", object, None),
        ("run_at", float, 0.0),
        ("played_seconds", float, 0.0),
    ],
    frozen=True,
    slots=True,
)
StartClicks = make_dataclass(
    "StartClicks", ["timeline", "lead_cues", "cues"], frozen=True, slots=True
)
SaveFree = make_dataclass("SaveFree", ["free_play"], frozen=True, slots=True)
FreeAdvance = make_dataclass(
    "FreeAdvance",
    ["free_play", ("commands", tuple, ()), ("saves", tuple, ())],
    frozen=True,
    slots=True,
)
FreeStats = make_dataclass(
    "FreeStats",
    ["hit_count", "on_time_share", "mean_offset", "spread", "seconds"],
    frozen=True,
    slots=True,
)

GRIDS = {"quarters": 1.0, "eighths": 0.5, "triplets": 1 / 3, "sixteenths": 0.25}
METERS = ["3/4", "4/4", "6/8", "12/8", "5/4", "7/8"]
BARS_PER_PAGE = 2


def free_bar(free_setup):
    length = TICKS * 4 * free_setup.numerator // free_setup.denominator
    return Bar(0, 0, length, free_setup.numerator, free_setup.denominator)


def bar_seconds(free_setup):
    frames = round(seconds_at(free_bar(free_setup).length, free_setup.bpm) * free_setup.rate)
    return frames / free_setup.rate


def grid_seconds(free_setup):
    return 60 / free_setup.bpm * GRIDS[free_setup.grid]


def page_seconds(free_setup):
    return bar_seconds(free_setup) * BARS_PER_PAGE


def click_start(free_setup):
    bar = free_bar(free_setup)
    rate = free_setup.rate
    bar_frames = round(bar_seconds(free_setup) * rate)
    lead = bar_frames * free_setup.count_in
    timeline = Timeline(0, lead, bar_frames, 0, True, 0)
    ticks = beats(bar)
    cues = [Cue(tick, "click", None, None, i == 0) for i, tick in enumerate(ticks)]
    lead_cues = [
        Cue(tick - bar.length * n, "count", None, None, i == 0)
        for n in range(free_setup.count_in, 0, -1)
        for i, tick in enumerate(ticks)
    ]
    return StartClicks(timeline, lead_cues, cues)


def start_free(free_play):
    setup = free_play.setup
    judging = grid.start(GridSetup(grid_seconds(setup), setup.windows))
    lead = setup.count_in * bar_seconds(setup)
    changed = FreePlay(setup, "playing", judging, -lead, 0.0)
    return FreeAdvance(changed, (click_start(setup),))


def stats_of(free_play):
    grades = free_play.judging.grades if free_play.judging else []
    found = [grade.offset for grade in grades]
    on_time = sum(grade.state == "on_time" for grade in grades)
    return FreeStats(
        len(grades),
        on_time / len(grades) if grades else 0.0,
        fmean(found) if found else 0.0,
        pstdev(found) if found else 0.0,
        max(0.0, free_play.run_at),
    )


def stop_free(free_play):
    if free_play.phase != "playing":
        return FreeAdvance(free_play)
    saves = []
    if free_play.played_seconds > 0:
        saves.append(SavePracticeTime(free_play.played_seconds))
    if free_play.judging.grades:
        saves.append(SaveFree(free_play))
    changed = replace(free_play, phase="stopped", played_seconds=0.0)
    return FreeAdvance(changed, (HaltEngine(),), tuple(saves))


def press_play(free_play):
    return stop_free(free_play) if free_play.phase == "playing" else start_free(free_play)


def advance_free(free_play, frame_input):
    if free_play.phase != "playing":
        return FreeAdvance(free_play)
    if frame_input.lost_device:
        return stop_free(free_play)
    judging = free_play.judging
    late = free_play.setup.windows.late
    for hit in frame_input.hits:
        if hit.at >= -late:
            judging = grid.on_hit(judging, hit)
    changed = replace(
        free_play,
        judging=judging,
        run_at=frame_input.run_at,
        played_seconds=free_play.played_seconds + frame_input.elapsed,
    )
    if changed.played_seconds < 30:
        return FreeAdvance(changed)
    save = SavePracticeTime(changed.played_seconds)
    return FreeAdvance(replace(changed, played_seconds=0.0), (), (save,))
