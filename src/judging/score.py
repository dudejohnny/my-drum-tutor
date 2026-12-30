from collections import Counter, defaultdict
from dataclasses import make_dataclass, replace
from statistics import fmean, pstdev

from src.chart.timing import bar_at
from src.judging.model import PLAYED_STATES, Extra, Grade, Judging, Target

Counts = make_dataclass(
    "Counts",
    [
        ("on_time", int, 0),
        ("early", int, 0),
        ("late", int, 0),
        ("soft", int, 0),
        ("loud", int, 0),
        ("missed", int, 0),
        ("extra", int, 0),
    ],
    frozen=True,
    slots=True,
)
Summary = make_dataclass(
    "Summary",
    ["score", "stars", "counts", "mean_offset", "spread", "best_streak"],
    frozen=True,
    slots=True,
)
DrumScore = make_dataclass(
    "DrumScore", ["drum", "score", "mean_offset", "count"], frozen=True, slots=True
)
BarInput = make_dataclass("BarInput", ["judging", "notes", "bars"], frozen=True, slots=True)
BarScore = make_dataclass(
    "BarScore", ["bar_index", "score", "early_late", "missed"], frozen=True, slots=True
)

HALF_STATES = ["early", "late", "soft", "loud"]
EXTRA_PENALTY = 0.2
STARS = [60, 80, 95]
BIN_SECONDS = 0.01


def count_states(grades, extras):
    states = Counter(grade.state for grade in grades if grade.state != "waiting")
    return Counts(**states, extra=len(extras))


def points(grades, extras):
    full = sum(grade.state == "on_time" for grade in grades)
    half = sum(grade.state in HALF_STATES for grade in grades)
    return full + half / 2 - EXTRA_PENALTY * len(extras)


def percent(grades, extras):
    if not grades:
        return 0.0
    return 100 * max(0.0, points(grades, extras)) / len(grades)


def stars_of(score):
    return sum(score >= threshold for threshold in STARS)


def offsets(grades):
    return [g.offset for g in grades if g.state in PLAYED_STATES and g.offset is not None]


def longest_streak(grades, extras):
    events = sorted(
        [(g.target.at, g.state == "on_time") for g in grades if g.state != "waiting"]
        + [(extra.at, False) for extra in extras]
    )
    best = run = 0
    for _, good in events:
        run = run + 1 if good else 0
        best = max(best, run)
    return best


def summary_of(grades, extras, best_streak):
    grades = [grade for grade in grades if grade.state != "waiting"]
    score = percent(grades, extras)
    found = offsets(grades)
    return Summary(
        score,
        stars_of(score),
        count_states(grades, extras),
        fmean(found) if found else 0.0,
        pstdev(found) if found else 0.0,
        best_streak,
    )


def summarise(judging):
    return summary_of(judging.grades, judging.extras, judging.best_streak)


def pass_summary(judging, pass_index):
    grades = [g for g in judging.grades if g.target.pass_index == pass_index]
    extras = [e for e in judging.extras if e.pass_index == pass_index]
    return summary_of(grades, extras, longest_streak(grades, extras))


def accuracy(judging):
    graded = [g for g in judging.grades if g.state != "waiting"]
    return percent(graded, judging.extras) if graded else None


def drum_scores(judging):
    grades = defaultdict(list)
    extras = defaultdict(list)
    for grade in judging.grades:
        grades[grade.target.drum].append(grade)
    for extra in judging.extras:
        extras[extra.drum].append(extra)
    return [
        DrumScore(
            drum,
            percent(found, extras[drum]),
            fmean(offsets(found)) if offsets(found) else 0.0,
            len(found),
        )
        for drum, found in grades.items()
    ]


def bar_scores(bar_input):
    bar_of_note = {
        note.id: bar_at(bar_input.bars, note.tick + 24).index for note in bar_input.notes
    }
    by_bar = defaultdict(list)
    for grade in bar_input.judging.grades:
        if grade.state != "waiting" and grade.target.note_id in bar_of_note:
            by_bar[bar_of_note[grade.target.note_id]].append(grade)
    return [
        BarScore(
            index,
            percent(grades, []),
            sum(g.state in ("early", "late") for g in grades),
            sum(g.state == "missed" for g in grades),
        )
        for index, grades in sorted(by_bar.items())
    ]


def offset_histogram(judging):
    late = judging.setup.windows.late
    bins = [0] * round(2 * late / BIN_SECONDS)
    for offset in offsets(judging.grades):
        index = int((offset + late) / BIN_SECONDS)
        bins[min(max(index, 0), len(bins) - 1)] += 1
    return bins


def stored_grades(judging):
    extras = [
        Grade(
            Target(None, e.pass_index, e.at, e.drum, None, "none", 0),
            "extra",
            None,
            e.velocity,
        )
        for e in judging.extras
    ]
    return [*judging.grades, *extras]


def restored_judging(grades, setup):
    extras = [
        Extra(g.target.at, g.target.drum, g.target.pass_index, g.velocity, 0.0)
        for g in grades
        if g.state == "extra"
    ]
    notes = [g for g in grades if g.state != "extra"]
    judging = Judging(setup, notes, extras, 0, 0, None)
    best = longest_streak(notes, extras)
    return replace(judging, best_streak=best)
