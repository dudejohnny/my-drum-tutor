from dataclasses import replace

from src.judging import matching, timed
from src.judging.matching import extend, rewind

__all__ = ["start", "on_hit", "on_time", "rewind", "extend"]


def start(judge_setup):
    return matching.start(replace(judge_setup, grades_dynamics=False))


def on_hit(judging, hit):
    judged = timed.on_hit(judging, hit)
    return judging if len(judged.extras) > len(judging.extras) else judged


def on_time(judging, at):
    return judging
