from bisect import bisect_right
from dataclasses import make_dataclass
from itertools import batched

from src.chart.model import bar_end

ChartLine = make_dataclass(
    "ChartLine",
    ["bars", "notes", "sections", "width", "show_sticking", ("previous_bar", object, None)],
    frozen=True,
    slots=True,
)

LEFT = 3.5
RIGHT = 1.0
PAD = 1.4
TOP = -6.6
BOTTOM = 7.4
EARLY_TICKS = 24
EDGE = 0.8


def line_bars(bars, per_line):
    return [list(group) for group in batched(bars, per_line, strict=False)]


def notes_between(notes, bars):
    start, end = bars[0].start - EARLY_TICKS, bar_end(bars[-1]) - EARLY_TICKS
    return [note for note in notes if start <= note.tick < end]


def tick_scale(chart_line):
    ticks = sum(bar.length for bar in chart_line.bars)
    return (chart_line.width - LEFT - RIGHT - PAD * len(chart_line.bars)) / ticks


def bar_index_at(chart_line, tick):
    starts = [bar.start for bar in chart_line.bars]
    return max(0, bisect_right(starts, tick) - 1)


def x_in_bar(chart_line, tick, position):
    elapsed = tick - chart_line.bars[0].start
    return LEFT + PAD * (position + 1) + elapsed * tick_scale(chart_line)


def x_at(chart_line, tick):
    return x_in_bar(chart_line, tick, bar_index_at(chart_line, tick))


def bar_line_x(chart_line, position):
    if position == len(chart_line.bars):
        return chart_line.width - RIGHT
    return x_in_bar(chart_line, chart_line.bars[position].start, position) - PAD


def note_x(chart_line, tick):
    position = bar_index_at(chart_line, tick + EARLY_TICKS)
    low = bar_line_x(chart_line, position) + EDGE
    high = bar_line_x(chart_line, position + 1) - EDGE
    return min(max(x_in_bar(chart_line, tick, position), low), high)


def tick_at_x(chart_line, x):
    for position, bar in enumerate(chart_line.bars):
        if x < bar_line_x(chart_line, position + 1) or position == len(chart_line.bars) - 1:
            offset = (x - bar_line_x(chart_line, position) - PAD) / tick_scale(chart_line)
            return bar.start + min(max(round(offset), 0), bar.length - 1)


def y_of(step):
    return 4 - step / 2
