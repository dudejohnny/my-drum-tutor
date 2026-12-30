from dataclasses import replace
from itertools import count
from operator import attrgetter


def shots_in_order(play):
    timeline = play.timeline
    yield from sorted(play.lead_shots, key=attrgetter("frame"))
    shots = sorted(play.shots, key=attrgetter("frame"))
    if not shots:
        return
    period = timeline.length + timeline.gap
    for k in count() if timeline.loops else range(1):
        for shot in shots:
            frame = k * period + shot.frame
            if frame >= timeline.start:
                yield replace(shot, frame=frame)
