from math import inf

from src.judging.matching import extend, rewind, start, with_extra, with_grade
from src.judging.model import Grade

__all__ = ["start", "on_hit", "on_time", "rewind", "extend", "hold_at"]

CHORD_SECONDS = 0.02
NEAR_SECONDS = 0.14


def open_chord(judging):
    at = None
    for i, grade in enumerate(judging.grades):
        if grade.state != "waiting":
            continue
        if at is None:
            at = grade.target.at
        if grade.target.at - at > CHORD_SECONDS:
            return
        yield i


def on_hit(judging, hit):
    for i in open_chord(judging):
        target = judging.grades[i].target
        if target.drum == hit.drum and abs(hit.at - target.at) <= NEAR_SECONDS:
            return with_grade(judging, i, Grade(target, "on_time", None, hit.velocity))
    return with_extra(judging, hit)


def on_time(judging, at):
    return judging


def hold_at(judging):
    return next((g.target.at for g in judging.grades if g.state == "waiting"), inf)
