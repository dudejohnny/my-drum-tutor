from math import floor

from src.audio.model import Cue, Timeline
from src.chart.model import bar_end
from src.chart.timing import bar_at, beats, seconds_at, tick_at
from src.judging.model import Target
from src.session.model import CountBeat, Place

SNAP_TICKS = 24
GRACE_TICKS = 30
ROLL_TICKS = 60


def first_bar(run_plan):
    return run_plan.chart.bars[run_plan.bar_range.first]


def range_start(run_plan):
    return first_bar(run_plan).start


def range_end(run_plan):
    return bar_end(run_plan.chart.bars[run_plan.bar_range.last])


def frames_of(run_plan, ticks):
    return round(seconds_at(ticks, run_plan.bpm) * run_plan.rate)


def exact_seconds(run_plan, ticks):
    return frames_of(run_plan, ticks) / run_plan.rate


def pass_seconds(run_plan):
    return exact_seconds(run_plan, range_end(run_plan) - range_start(run_plan))


def gap_seconds(run_plan):
    return exact_seconds(run_plan, run_plan.gap_bars * first_bar(run_plan).length)


def period(run_plan):
    return pass_seconds(run_plan) + gap_seconds(run_plan)


def pass_of(run_plan, run_seconds):
    if not run_plan.loops:
        return 0
    return max(0, floor((run_seconds + 1e-9) / period(run_plan)))


def place_at(run_plan, run_seconds):
    pass_index = pass_of(run_plan, run_seconds)
    inside = run_seconds - (pass_index * period(run_plan) if run_plan.loops else 0)
    length = range_end(run_plan) - range_start(run_plan)
    tick = min(max(tick_at(inside, run_plan.bpm), 0), length)
    return Place(pass_index, range_start(run_plan) + tick)


def seconds_in_pass(run_plan, tick):
    return seconds_at(tick - range_start(run_plan), run_plan.bpm)


def bar_position(run_plan, bar_index):
    return seconds_in_pass(run_plan, run_plan.chart.bars[bar_index].start)


def notes_in_range(run_plan):
    low, high = range_start(run_plan) - SNAP_TICKS, range_end(run_plan) - SNAP_TICKS
    return [note for note in run_plan.chart.notes if low <= note.tick < high]


def targets_for_pass(run_plan, pass_index):
    offset = pass_index * period(run_plan) if run_plan.loops else 0.0
    return [
        Target(
            note.id,
            pass_index,
            offset + seconds_in_pass(run_plan, note.tick),
            note.drum,
            note.level,
            note.ornament,
            seconds_at(note.span, run_plan.bpm),
        )
        for note in notes_in_range(run_plan)
    ]


def start_bar_of(run_plan, start_at):
    tick = place_at(run_plan, start_at).tick
    return bar_at(run_plan.chart.bars, min(tick + 1, range_end(run_plan) - 1))


def lead_seconds(timeline_input):
    run_plan = timeline_input.run_plan
    bar = start_bar_of(run_plan, timeline_input.start_at)
    return exact_seconds(run_plan, run_plan.count_in * bar.length)


def timeline(timeline_input):
    run_plan = timeline_input.run_plan
    rate = run_plan.rate
    return Timeline(
        round(timeline_input.start_at * rate),
        round(lead_seconds(timeline_input) * rate),
        round(pass_seconds(run_plan) * rate),
        round(gap_seconds(run_plan) * rate),
        run_plan.loops,
        frames_of(run_plan, range_start(run_plan)),
    )


def count_cues(bar, *, offset, count):
    for number in range(count):
        for beat, tick in enumerate(beats(bar)):
            at = offset + number * bar.length + tick - bar.start
            yield Cue(at, "count", None, None, beat == 0)


def lead_cues(timeline_input):
    run_plan = timeline_input.run_plan
    bar = start_bar_of(run_plan, timeline_input.start_at)
    start_tick = tick_at(timeline_input.start_at, run_plan.bpm)
    offset = round(start_tick) - run_plan.count_in * bar.length
    return list(count_cues(bar, offset=offset, count=run_plan.count_in))


def click_cues(run_plan):
    start = range_start(run_plan)
    bars = run_plan.chart.bars[run_plan.bar_range.first : run_plan.bar_range.last + 1]
    cues = [
        Cue(tick - start, "click", None, None, number == 0)
        for bar in bars
        for number, tick in enumerate(beats(bar))
    ]
    gap = count_cues(
        first_bar(run_plan), offset=range_end(run_plan) - start, count=run_plan.gap_bars
    )
    return [*cues, *gap]


def strike_ticks(note):
    if note.ornament == "roll":
        return range(0, note.span + 1, ROLL_TICKS)
    graces = {"flam": 1, "drag": 2}.get(note.ornament, 0)
    return [-i * GRACE_TICKS for i in range(graces, -1, -1)]


def drum_cues(run_plan):
    start = range_start(run_plan)
    return [
        Cue(
            max(0, note.tick + offset - start),
            "drums",
            note.drum,
            note.level if offset == 0 or note.ornament == "roll" else "ghost",
            False,
        )
        for note in notes_in_range(run_plan)
        for offset in strike_ticks(note)
    ]


def count_beat_at(bar, into):
    ticks = beats(bar)
    length = bar.length / len(ticks)
    return CountBeat(int(into / length) % len(ticks) + 1, len(ticks))


def count_in_beat(count_in_input):
    run_plan = count_in_input.run_plan
    at, start_at = count_in_input.run_seconds, count_in_input.start_at
    if at < start_at:
        bar = start_bar_of(run_plan, start_at)
        elapsed = run_plan.count_in * bar.length - tick_at(start_at - at, run_plan.bpm)
        return count_beat_at(bar, max(0, elapsed)) if run_plan.count_in else None
    if run_plan.loops and run_plan.gap_bars:
        inside = at % period(run_plan)
        if inside >= pass_seconds(run_plan):
            into = tick_at(inside - pass_seconds(run_plan), run_plan.bpm)
            return count_beat_at(first_bar(run_plan), into)
    return None
