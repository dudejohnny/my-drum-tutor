from bisect import bisect_right
from dataclasses import make_dataclass
from operator import attrgetter

ClockLine = make_dataclass("ClockLine", ["frame", "moment", "rate"], frozen=True, slots=True)
ClockView = make_dataclass("ClockView", ["clock_line", "segments"], frozen=True, slots=True)

SMOOTHING = 0.02
JUMP_SECONDS = 0.02


def adapt(clock_line, reading):
    predicted = clock_line.moment + (reading.frame - clock_line.frame) / clock_line.rate
    error = reading.moment - predicted
    if abs(error) > JUMP_SECONDS:
        return ClockLine(reading.frame, reading.moment, clock_line.rate)
    return ClockLine(reading.frame, predicted + SMOOTHING * error, clock_line.rate)


def frame_at(clock_line, moment):
    return clock_line.frame + (moment - clock_line.moment) * clock_line.rate


def run_seconds(clock_view, moment):
    frame = frame_at(clock_view.clock_line, moment)
    segments = clock_view.segments
    if not segments:
        return 0.0
    index = max(0, bisect_right(segments, frame, key=attrgetter("frame")) - 1)
    segment = segments[index]
    played = frame - segment.frame if segment.rolling else 0
    return (segment.run_frame + played) / clock_view.clock_line.rate
