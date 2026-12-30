from dataclasses import make_dataclass
from statistics import median

from src.chart.model import Thresholds
from src.outcome import Outcome

VelocitySamples = make_dataclass(
    "VelocitySamples", ["soft", "medium", "hard"], frozen=True, slots=True
)

NEED_HITS = "Play a few soft, medium and hard hits first."
NOT_APART = "Soft, medium and hard hits sound too alike. Try again with more contrast."


def median_offset(judging):
    found = [grade.offset for grade in judging.grades]
    return median(found) if found else 0.0


def velocity_ranges(velocity_samples):
    groups = [velocity_samples.soft, velocity_samples.medium, velocity_samples.hard]
    if not all(groups):
        return Outcome(None, NEED_HITS)
    soft, medium, hard = (median(group) for group in groups)
    if not soft < medium < hard:
        return Outcome(None, NOT_APART)
    return Outcome(Thresholds(int((soft + medium) / 2), int((medium + hard) / 2 + 0.5)))
