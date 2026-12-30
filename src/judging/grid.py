from dataclasses import replace

from src.judging.model import Grade, Judging, Last, Target

__all__ = ["start", "on_hit", "on_time", "rewind", "extend"]


def start(grid_setup):
    return Judging(grid_setup, [], [], 0, 0, None)


def on_hit(judging, hit):
    setup = judging.setup
    point = round(hit.at / setup.step) * setup.step
    offset = hit.at - point
    if abs(offset) <= setup.windows.on_time:
        state = "on_time"
    else:
        state = "early" if offset < 0 else "late"
    target = Target(None, 0, point, hit.drum, hit.level, "none", 0)
    streak = judging.streak + 1 if state == "on_time" else 0
    return replace(
        judging,
        grades=[*judging.grades, Grade(target, state, offset, hit.velocity)],
        streak=streak,
        best_streak=max(streak, judging.best_streak),
        last=Last(hit.drum, offset, state),
    )


def on_time(judging, at):
    return judging


def rewind(judging, at):
    grades = [g for g in judging.grades if g.target.at + g.offset < at]
    if len(grades) == len(judging.grades):
        return judging
    return replace(judging, grades=grades, streak=0, last=None)


def extend(judging, targets):
    return judging
