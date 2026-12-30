from dataclasses import replace

from src.chart.model import LEVELS
from src.judging.matching import (
    extend,
    indexes_between,
    rewind,
    start,
    with_extra,
    with_grade,
)
from src.judging.model import Grade

__all__ = ["start", "on_hit", "on_time", "rewind", "extend"]

ORNAMENT_REACH = 10.0


def state_of(hit, target, setup):
    offset = hit.at - target.at
    if abs(offset) > setup.windows.on_time:
        return "early" if offset < 0 else "late"
    if setup.grades_dynamics and hit.level and target.level and hit.level != target.level:
        return "soft" if LEVELS.index(hit.level) < LEVELS.index(target.level) else "loud"
    return "on_time"


def grade_of(hit, target, setup):
    state = state_of(hit, target, setup)
    return Grade(target, state, hit.at - target.at, hit.velocity)


def ornament_covers(target, hit, windows):
    if target.ornament == "none":
        return False
    if target.ornament == "roll":
        low, high = target.at - windows.on_time, target.at + target.span + windows.on_time
    else:
        low, high = target.at - target.span - windows.late, target.at + windows.on_time
    return low <= hit.at <= high


def nearest(judging, indexes, hit):
    return min(
        indexes,
        key=lambda i: (abs(hit.at - judging.grades[i].target.at), judging.grades[i].target.at),
        default=None,
    )


def on_hit(judging, hit):
    grades, windows = judging.grades, judging.setup.windows
    close = indexes_between(grades, low=hit.at - windows.late, high=hit.at + windows.late)
    free = nearest(
        judging,
        (
            i
            for i in close
            if grades[i].state == "waiting" and grades[i].target.drum == hit.drum
        ),
        hit,
    )
    reach = indexes_between(grades, low=hit.at - ORNAMENT_REACH, high=hit.at + ORNAMENT_REACH)
    taken = nearest(
        judging,
        (
            i
            for i in reach
            if grades[i].state not in ("waiting", "missed")
            and grades[i].target.drum == hit.drum
            and ornament_covers(grades[i].target, hit, windows)
        ),
        hit,
    )
    if taken is not None:
        graced = grades[taken].target
        if free is None or abs(hit.at - graced.at) < abs(hit.at - grades[free].target.at):
            if abs(hit.at - graced.at) >= abs(grades[taken].offset):
                return judging
            return regrade(judging, taken, grade_of(hit, graced, judging.setup))
    if free is None:
        return with_extra(judging, hit)
    return with_grade(judging, free, grade_of(hit, grades[free].target, judging.setup))


def regrade(judging, index, grade):
    changed = with_grade(judging, index, grade)
    if judging.grades[index].state == grade.state == "on_time":
        return replace(changed, streak=judging.streak, best_streak=judging.best_streak)
    return changed


def on_time(judging, at):
    grades, late = judging.grades, judging.setup.windows.late
    expired = [
        i
        for i in indexes_between(grades, low=float("-inf"), high=at - late)
        if grades[i].state == "waiting" and grades[i].target.at + late < at
    ]
    for i in expired:
        judging = with_grade(judging, i, Grade(grades[i].target, "missed", None, None))
    return judging
