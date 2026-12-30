from collections import Counter, defaultdict
from itertools import groupby, pairwise
from operator import attrgetter

from src.chart.drums import CHART_PITCHES, DRUM_BY_NAME, FEET, pitch_name
from src.chart.model import Check, Fix
from src.chart.timing import bar_at

FASTEST_TICKS = 120


def crowded_chords(chart):
    for tick, group in groupby(chart.notes, attrgetter("tick")):
        hands = [note for note in group if note.drum not in FEET]
        if len(hands) > 2:
            bar = bar_at(chart.bars, tick).index
            third = hands[-1]
            label = DRUM_BY_NAME[third.drum].label
            yield Check(
                bar,
                f"Bar {bar + 1}: {len(hands)} hand notes at once. Delete the {label}?",
                [Fix(third.id, "delete", None)],
            )


def fast_notes(chart):
    by_drum = defaultdict(list)
    for note in chart.notes:
        by_drum[note.drum].append(note)
    for drum, notes in by_drum.items():
        for before, after in pairwise(notes):
            if before.ornament != "roll" and after.tick - before.tick < FASTEST_TICKS:
                bar = bar_at(chart.bars, after.tick).index
                label = DRUM_BY_NAME[drum].label
                yield Check(
                    bar,
                    f"Bar {bar + 1}: two {label} notes faster than 32nds.",
                    [Fix(after.id, "delete", None)],
                )


def missing_pitches(source, chart):
    charted = {note.id for note in chart.notes}
    counts = Counter(
        raw.pitch
        for raw in source.raw_notes
        if raw.pitch not in CHART_PITCHES and raw.id not in charted
    )
    for pitch, count in sorted(counts.items()):
        first = next(raw for raw in source.raw_notes if raw.pitch == pitch)
        yield Check(
            bar_at(chart.bars, first.tick).index,
            f"{pitch_name(pitch)} ({count}×) is not on the chart.",
            [],
        )


def checks(source, chart):
    warnings = [Check(None, warning, []) for warning in source.warnings]
    return [
        *warnings,
        *crowded_chords(chart),
        *fast_notes(chart),
        *missing_pitches(source, chart),
    ]
