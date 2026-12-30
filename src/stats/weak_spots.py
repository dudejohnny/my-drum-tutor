from collections import defaultdict
from dataclasses import make_dataclass
from itertools import chain
from operator import attrgetter
from statistics import fmean

from src.chart.timing import bar_at
from src.judging.score import percent

WeakInput = make_dataclass("WeakInput", ["run_records", "chart"], frozen=True, slots=True)
WeakBar = make_dataclass("WeakBar", ["bar_index", "score"], frozen=True, slots=True)
SectionScore = make_dataclass("SectionScore", ["section", "score"], frozen=True, slots=True)
WeakDrum = make_dataclass("WeakDrum", ["drum", "score"], frozen=True, slots=True)

RECENT = 5
WEAK_BELOW = 90


def recent(run_records):
    return sorted(run_records, key=attrgetter("started_at"))[-RECENT:]


def bar_means(weak_input):
    chart = weak_input.chart
    bar_of_note = {note.id: bar_at(chart.bars, note.tick + 24).index for note in chart.notes}
    scores = defaultdict(list)
    for run in recent(weak_input.run_records):
        by_bar = defaultdict(list)
        for grade in run.grades:
            if grade.target.note_id in bar_of_note:
                by_bar[bar_of_note[grade.target.note_id]].append(grade)
        for index, grades in by_bar.items():
            scores[index].append(percent(grades, []))
    return {index: fmean(found) for index, found in sorted(scores.items())}


def weak_bars(weak_input):
    bars = [
        WeakBar(index, score)
        for index, score in bar_means(weak_input).items()
        if score < WEAK_BELOW
    ]
    return sorted(bars, key=attrgetter("score"))


def section_scores(weak_input):
    means = bar_means(weak_input)
    for section in weak_input.chart.sections:
        found = [means[i] for i in range(section.first_bar, section.last_bar + 1) if i in means]
        yield SectionScore(section, fmean(found) if found else None)


def weak_section(weak_input):
    weak = [
        found
        for found in section_scores(weak_input)
        if found.score is not None and found.score < WEAK_BELOW
    ]
    return min(weak, key=attrgetter("score"), default=None)


def weak_drums(run_records):
    by_drum = defaultdict(list)
    for grade in chain.from_iterable(run.grades for run in recent(run_records)):
        if grade.state != "extra":
            by_drum[grade.target.drum].append(grade)
    drums = [WeakDrum(drum, percent(grades, [])) for drum, grades in by_drum.items()]
    return sorted((d for d in drums if d.score < WEAK_BELOW), key=attrgetter("score"))
