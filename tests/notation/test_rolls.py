import pytest

from src.chart.model import Bar, Note
from src.notation import full, heads
from src.notation.layout import ChartLine


def roll_line(span):
    bar = Bar(0, 0, 3840, 4, 4)
    note = Note("n", 0, "snare", "normal", None, "roll", span)
    return ChartLine([bar], [note], [], 60, False)


@pytest.mark.parametrize("style", [full, heads])
def test_a_long_roll_is_drawn_out_to_its_end(style):
    paths = [s for s in style.line_shapes(roll_line(2880)) if hasattr(s, "points")]
    assert max(x for p in paths for x, _ in p.points if p.role == "note") > 40


def test_no_rest_is_written_under_a_roll():
    def rests(span):
        shapes = full.line_shapes(roll_line(span))
        return [s for s in shapes if s.role == "stem" and hasattr(s, "points")]

    assert len(rests(2880)) < len(rests(0))
