from dataclasses import make_dataclass
from operator import attrgetter

from src.judging.score import stars_of

TempoBest = make_dataclass("TempoBest", ["bpm", "score", "stars"], frozen=True, slots=True)

TREND = 10


def counted(run_records, strictness):
    whole = (r for r in run_records if r.whole and r.strictness == strictness)
    return sorted(whole, key=attrgetter("started_at"))


def best_score(run_records, strictness):
    return max((r.score for r in counted(run_records, strictness)), default=None)


def best_by_tempo(run_records, strictness):
    best = {}
    for run in counted(run_records, strictness):
        best[run.bpm] = max(run.score, best.get(run.bpm, 0))
    return [TempoBest(bpm, score, stars_of(score)) for bpm, score in sorted(best.items())]


def trend(run_records, strictness):
    return [run.score for run in counted(run_records, strictness)[-TREND:]]


def is_new_best(run_record, previous_records):
    earlier = [
        r.score
        for r in counted(previous_records, run_record.strictness)
        if r.bpm == run_record.bpm and r.id != run_record.id
    ]
    return run_record.whole and run_record.score > max(earlier, default=0)
