import random

import pytest

from src.chart.model import Bar, Note, Section
from src.notation import full, heads
from src.notation.layout import (
    EDGE,
    ChartLine,
    bar_line_x,
    line_bars,
    notes_between,
    tick_at_x,
    x_at,
)
from src.notation.rhythm import BeatInput, beat_rhythm
from src.notation.shapes import Text

STYLES = [full, heads]


def note(tick, drum="snare", **fields):
    values = {"level": "normal", "sticking": None, "ornament": "none", "span": 0} | fields
    return Note(f"{tick}:{drum}", tick, drum, **values)


def bar_of(numerator, denominator, index=0, start=0):
    return Bar(index, start, 3840 * numerator // denominator, numerator, denominator)


def rhythm(ticks, bar):
    events = beat_rhythm(BeatInput([note(t) for t in ticks], bar))
    return [(e.value, e.dots, e.tuplet, bool(e.note_ids)) for e in events]


E, R = True, False


@pytest.mark.parametrize(
    ("ticks", "bar", "expected"),
    [
        ([0, 480], bar_of(2, 4), [(8, 0, None, E)] * 2 + [(4, 0, None, R)]),
        ([0, 720], bar_of(1, 4), [(8, 1, None, E), (16, 0, None, E)]),
        ([0, 320, 640], bar_of(1, 4), [(8, 0, 3, E)] * 3),
        ([i * 160 for i in range(6)], bar_of(1, 4), [(16, 0, 6, E)] * 6),
        ([i * 480 for i in range(6)], bar_of(6, 8), [(8, 0, None, E)] * 6),
        (
            [0, 960, 1920],
            bar_of(7, 8),
            [(4, 0, None, E), (4, 0, None, E), (4, 1, None, E)],
        ),
        ([240, 720], bar_of(1, 4), [(16, 0, None, R), (8, 0, None, E), (16, 0, None, E)]),
        ([], bar_of(4, 4), [(1, 0, None, R)]),
        ([0, 640], bar_of(1, 4), [(4, 0, 3, E), (8, 0, 3, E)]),
    ],
)
def test_rhythm(ticks, bar, expected):
    assert rhythm(ticks, bar) == expected


def test_a_note_played_early_belongs_to_the_beat_it_is_meant_for():
    first, second = bar_of(1, 4), bar_of(1, 4, 1, 960)
    early = [note(950)]
    assert notes_between(early, [first]) == []
    assert beat_rhythm(BeatInput(early, second))[0].note_ids == ["950:snare"]


METERS = [(4, 4), (3, 4), (6, 8), (12, 8), (5, 8), (7, 8), (2, 2), (5, 4)]


def test_values_in_a_bar_always_sum_to_its_length():
    rng = random.Random(7)
    for _ in range(1500):
        bar = bar_of(*rng.choice(METERS))
        ticks = [rng.randrange(0, bar.length - 30) for _ in range(rng.randrange(0, 24))]
        events = beat_rhythm(BeatInput([note(t) for t in ticks], bar))
        assert abs(sum(e.length for e in events) - bar.length) <= 2, (bar, ticks)
        assert all(e.value in (1, 2, 4, 8, 16, 32) for e in events)


def sample_line(per_line, width=110.0):
    bars = [bar_of(4, 4, i, i * 3840) for i in range(per_line)]
    rng = random.Random(per_line)
    notes = []
    for bar in bars:
        ticks = [0, 480, 960, 1440, 2000, 2480, 3360, bar.length - 120, bar.length - 40]
        notes += [note(bar.start + t, rng.choice(["snare", "crash", "kick"])) for t in ticks]
    notes += [note(100, "tom_1", ornament="flam", level="accent", sticking="R", span=40)]
    return ChartLine(bars, notes, [Section("Verse", 0, 9)], width, True)


@pytest.mark.parametrize("per_line", range(1, 9))
@pytest.mark.parametrize("style", STYLES)
def test_every_note_has_a_head_clear_of_the_bar_lines(style, per_line):
    chart_line = sample_line(per_line)
    shapes = style.line_shapes(chart_line)
    drawn = {s.note_id for s in shapes if s.role == "note"}
    assert drawn == {n.id for n in chart_line.notes}
    lines = [bar_line_x(chart_line, i) for i in range(per_line + 1)]
    heads_drawn = [s for s in shapes if s.role == "note" and getattr(s, "rx", 0) >= 0.5]
    assert heads_drawn
    for shape in heads_drawn:
        assert min(abs(shape.x - x) for x in lines) >= EDGE - 1e-9


@pytest.mark.parametrize("per_line", [1, 4, 8])
def test_x_strictly_increases_and_inverts(per_line):
    chart_line = sample_line(per_line)
    ticks = range(0, per_line * 3840, 97)
    xs = [x_at(chart_line, t) for t in ticks]
    assert all(a < b for a, b in zip(xs, xs[1:], strict=False))
    for tick, x in zip(ticks, xs, strict=True):
        assert abs(tick_at_x(chart_line, x) - tick) <= 1
    assert tick_at_x(chart_line, x_at(chart_line, 0) - 1) == 0


def test_bars_are_grouped_into_lines():
    assert [len(line) for line in line_bars(list(range(10)), 4)] == [4, 4, 2]


@pytest.mark.parametrize("style", STYLES)
def test_labels_stickings_and_time_signature(style):
    texts = [s.text for s in style.line_shapes(sample_line(2)) if isinstance(s, Text)]
    assert {"1", "2", "Verse", "R", "4"} <= set(texts)
