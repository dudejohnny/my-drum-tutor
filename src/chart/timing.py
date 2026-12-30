from bisect import bisect_right
from itertools import accumulate
from operator import attrgetter

from src.chart.model import TICKS


def seconds_at(tick, bpm):
    return tick * 60 / (TICKS * bpm)


def tick_at(seconds, bpm):
    return seconds * bpm * TICKS / 60


def bar_at(bars, tick):
    return bars[max(0, bisect_right(bars, tick, key=attrgetter("start")) - 1)]


def is_compound(bar):
    return bar.denominator == 8 and bar.numerator > 3 and bar.numerator % 3 == 0


def beat_ticks(bar):
    if bar.denominator == 4:
        return TICKS
    if bar.denominator == 2:
        return TICKS * 2
    return TICKS * 3 // 2 if is_compound(bar) else TICKS // 2


def beats(bar):
    return list(range(bar.start, bar.start + bar.length, beat_ticks(bar)))


def beam_groups(bar):
    eighth = TICKS // 2
    irregular = {5: [3, 2], 7: [2, 2, 3]}
    if bar.denominator == 8 and bar.numerator in irregular:
        sizes = [size * eighth for size in irregular[bar.numerator]]
        return list(accumulate(sizes[:-1], initial=bar.start))
    if bar.denominator == 2:
        return list(range(bar.start, bar.start + bar.length, TICKS))
    return beats(bar)
