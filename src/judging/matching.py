from bisect import bisect_left, bisect_right
from dataclasses import replace
from operator import attrgetter

from src.judging.model import Extra, Grade, Judging, Last

target_at = attrgetter("target.at")


def waiting_grade(target):
    return Grade(target, "waiting", None, None)


def start(judge_setup):
    targets = sorted(judge_setup.targets, key=attrgetter("at"))
    return Judging(judge_setup, [waiting_grade(t) for t in targets], [], 0, 0, None)


def indexes_between(grades, *, low, high):
    return range(
        bisect_left(grades, low, key=target_at), bisect_right(grades, high, key=target_at)
    )


def with_grade(judging, index, grade):
    grades = judging.grades.copy()
    grades[index] = grade
    streak = judging.streak + 1 if grade.state == "on_time" else 0
    return replace(
        judging,
        grades=grades,
        streak=streak,
        best_streak=max(streak, judging.best_streak),
        last=Last(grade.target.drum, grade.offset, grade.state),
    )


def pass_near(judging, at):
    grades = judging.grades
    if not grades:
        return 0
    index = bisect_left(grades, at, key=target_at)
    near = grades[max(0, index - 1) : index + 1]
    return min(near, key=lambda grade: abs(grade.target.at - at)).target.pass_index


def with_extra(judging, hit):
    extra = Extra(hit.at, hit.drum, pass_near(judging, hit.at), hit.velocity, hit.moment)
    return replace(
        judging,
        extras=[*judging.extras, extra],
        streak=0,
        last=Last(hit.drum, None, "extra"),
    )


def rewind(judging, at):
    grades = [
        waiting_grade(g.target) if g.target.at >= at and g.state != "waiting" else g
        for g in judging.grades
    ]
    extras = [extra for extra in judging.extras if extra.at < at]
    if grades == judging.grades and len(extras) == len(judging.extras):
        return judging
    return replace(judging, grades=grades, extras=extras, streak=0, last=None)


def extend(judging, targets):
    oldest = min(target.pass_index for target in targets) - 1
    added = [waiting_grade(t) for t in sorted(targets, key=attrgetter("at"))]
    kept = [g for g in judging.grades if g.target.pass_index >= oldest]
    extras = [extra for extra in judging.extras if extra.pass_index >= oldest]
    return replace(judging, grades=[*kept, *added], extras=extras)
