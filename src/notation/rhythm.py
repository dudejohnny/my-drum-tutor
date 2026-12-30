from dataclasses import make_dataclass
from itertools import pairwise
from operator import attrgetter

from src.chart.model import TICKS, bar_end
from src.chart.timing import beam_groups
from src.notation.layout import EARLY_TICKS

BeatInput = make_dataclass("BeatInput", ["notes", "bar"], frozen=True, slots=True)
RhythmEvent = make_dataclass(
    "RhythmEvent",
    ["tick", "note_ids", "value", "dots", "tuplet", "length"],
    frozen=True,
    slots=True,
)
Group = make_dataclass("Group", ["start", "end"], frozen=True, slots=True)
Onset = make_dataclass("Onset", ["tick", "note_ids"], frozen=True, slots=True)
Slot = make_dataclass("Slot", ["index", "note_ids"], frozen=True, slots=True)
Fit = make_dataclass("Fit", ["division", "slots", "error"], frozen=True, slots=True)

WHOLE = TICKS * 4
CHORD_TICKS = 20
SNAP_TICKS = 24
SIMPLE = [1, 2, 4, 3, 6, 8]
DOTTED = [1, 3, 6, 12, 2, 4]
SIZES = [12, 8, 6, 4, 3, 2, 1]


def is_dotted(group):
    return group.end - group.start == TICKS * 3 // 2


def groups_of(bar):
    starts = [*beam_groups(bar), bar_end(bar)]
    return [Group(start, end) for start, end in pairwise(starts)]


def chords(notes):
    onsets = []
    for note in sorted(notes, key=attrgetter("tick")):
        if onsets and note.tick - onsets[-1].tick <= CHORD_TICKS:
            onsets[-1] = Onset(onsets[-1].tick, [*onsets[-1].note_ids, note.id])
        else:
            onsets.append(Onset(note.tick, [note.id]))
    return onsets


def fit(onsets, group, division):
    step = (group.end - group.start) / division
    slots = []
    errors = []
    for onset in onsets:
        index = min(max(round((onset.tick - group.start) / step), 0), division - 1)
        errors.append(abs(onset.tick - group.start - index * step))
        if slots and slots[-1].index == index:
            slots[-1] = Slot(index, [*slots[-1].note_ids, *onset.note_ids])
        else:
            slots.append(Slot(index, onset.note_ids))
    return Fit(division, slots, errors)


def best_fit(onsets, group):
    fits = [fit(onsets, group, d) for d in (DOTTED if is_dotted(group) else SIMPLE)]
    distinct = [f for f in fits if len(f.slots) == len(onsets)]
    exact = next((f for f in distinct if max(f.error) <= SNAP_TICKS), None)
    if exact:
        return exact
    if distinct:
        return min(distinct, key=lambda f: sum(f.error))
    return fit(onsets, group, 12 if is_dotted(group) else 8)


def tuplet_of(group, division):
    return division if division in ((2, 4) if is_dotted(group) else (3, 6)) else None


def written_ticks(length, tuplet):
    if tuplet is None:
        return length
    return length * 3 / 2 if tuplet in (3, 6) else length * 2 / 3


def event_of(*, tick, note_ids, length, tuplet):
    written = written_ticks(length, tuplet)
    base = round(WHOLE / written, 6)
    dots = int(not base.is_integer() or int(base).bit_count() != 1)
    value = round(WHOLE / (written / 1.5 if dots else written))
    return RhythmEvent(tick, note_ids, value, dots, tuplet, length)


def split_slots(count):
    while count:
        size = next(size for size in SIZES if size <= count)
        yield size
        count -= size


def group_events(onsets, group):
    if not onsets:
        yield from rest_events(group)
        return
    chosen = best_fit(onsets, group)
    division = chosen.division
    step = (group.end - group.start) / division
    tuplet = tuplet_of(group, division)
    first = chosen.slots[0].index
    cursor = 0
    for size in split_slots(first):
        tick = round(group.start + cursor * step)
        yield event_of(tick=tick, note_ids=[], length=round(size * step), tuplet=tuplet)
        cursor += size
    ends = [slot.index for slot in chosen.slots[1:]] + [division]
    for slot, end in zip(chosen.slots, ends, strict=True):
        cursor = slot.index
        note_ids = slot.note_ids
        for size in split_slots(end - slot.index):
            tick = round(group.start + cursor * step)
            yield event_of(
                tick=tick, note_ids=note_ids, length=round(size * step), tuplet=tuplet
            )
            cursor += size
            note_ids = []


def rest_events(group):
    tick = group.start
    for value in [1, 2, 4, 8, 16, 32]:
        length = WHOLE // value
        dotted = length * 3 // 2
        if group.end - tick == dotted:
            yield RhythmEvent(tick, [], value, 1, None, dotted)
            return
        while group.end - tick >= length:
            yield RhythmEvent(tick, [], value, 0, None, length)
            tick += length


def group_notes(beat_input, group):
    return [
        note
        for note in beat_input.notes
        if group.start - EARLY_TICKS <= note.tick < group.end - EARLY_TICKS
    ]


def bar_groups(beat_input):
    for group in groups_of(beat_input.bar):
        yield list(group_events(chords(group_notes(beat_input, group)), group))


def beat_rhythm(beat_input):
    bar = beat_input.bar
    events = [event for group in bar_groups(beat_input) for event in group]
    if not any(event.note_ids for event in events):
        return [RhythmEvent(bar.start, [], 1, 0, None, bar.length)]
    return events
