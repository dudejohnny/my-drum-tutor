from collections import defaultdict
from dataclasses import make_dataclass, replace
from itertools import pairwise
from operator import attrgetter

from src.chart.timing import seconds_at

OrnamentInput = make_dataclass(
    "OrnamentInput", ["notes", "bpm", "plain"], frozen=True, slots=True
)

GRACE_SECONDS = 0.045
GRACE_TICKS = 100
ROLL_TICKS = 116
GRACED = {"snare", "tom_1", "tom_2", "floor_tom"}
GRACE_NAMES = {2: "flam", 3: "drag", 4: "drag"}


def is_grace_gap(ticks, bpm):
    return ticks < GRACE_TICKS and seconds_at(ticks, bpm) <= GRACE_SECONDS


def runs(notes):
    run = notes[:1]
    for before, after in pairwise(notes):
        if after.tick - before.tick < ROLL_TICKS:
            run.append(after)
        else:
            yield run
            run = [after]
    yield run


def grouped(run, ornament_input):
    graces = all(
        is_grace_gap(after.tick - before.tick, ornament_input.bpm)
        for before, after in pairwise(run)
    )
    first, last = run[0], run[-1]
    if graces and 2 <= len(run) <= 4 and first.drum in GRACED:
        main = replace(last, ornament=GRACE_NAMES[len(run)], span=last.tick - first.tick)
    elif len(run) >= 4:
        main = replace(first, ornament="roll", span=last.tick - first.tick)
    else:
        return run
    return run if main.id in ornament_input.plain else [main]


def recognise(ornament_input):
    by_drum = defaultdict(list)
    for note in sorted(ornament_input.notes, key=attrgetter("tick")):
        by_drum[note.drum].append(note)
    found = [
        note
        for notes in by_drum.values()
        for run in runs(notes)
        for note in grouped(run, ornament_input)
    ]
    return sorted(found, key=attrgetter("tick", "drum"))
