from src.chart.model import Bar, BarRange, Chart, Note, Section
from src.judging.model import Grade, Target
from src.stats import bests, suggestions, weak_spots
from src.store.model import RunRecord


def run(id, score, *, bpm=100, whole=True, strictness="standard", grades=()):
    return RunRecord(
        id=id,
        user_id=1,
        song_id="s",
        started_at=f"2026-12-{id:02}T10:00:00",
        bpm=bpm,
        song_bpm=100,
        first_bar=0,
        whole=whole,
        strictness=strictness,
        source="keyboard",
        device="",
        score=score,
        summary=None,
        grades=list(grades),
        hits=[],
    )


def test_bests_count_only_whole_runs_of_one_strictness():
    runs = [
        run(1, 60),
        run(2, 90, whole=False),
        run(3, 99, strictness="strict"),
        run(4, 82, bpm=80),
    ]
    assert bests.best_score(runs, "standard") == 82
    assert [(b.bpm, b.score, b.stars) for b in bests.best_by_tempo(runs, "standard")] == [
        (80, 82, 2),
        (100, 60, 1),
    ]
    assert bests.trend(runs, "standard") == [60, 82]
    assert bests.best_score([], "standard") is None
    assert bests.is_new_best(run(5, 70), runs)
    assert not bests.is_new_best(run(5, 50), runs)
    assert not bests.is_new_best(run(5, 70, whole=False), runs)


def grade(note_id, state, drum="snare"):
    return Grade(Target(note_id, 0, 0.0, drum, "normal", "none", 0), state, 0.0, 90)


def chart():
    bars = [Bar(i, i * 3840, 3840, 4, 4) for i in range(3)]
    notes = [Note(str(i), i * 3840, "snare", "normal", None, "none", 0) for i in range(3)]
    sections = [Section("A", 0, 0), Section("B", 1, 2)]
    return Chart(100, bars, notes, sections, True)


def test_weak_bars_sections_and_drums_over_the_last_five_runs():
    old = run(1, 0, grades=[grade("0", "missed")])
    grades = [grade("0", "on_time"), grade("1", "missed", "kick"), grade("2", "late")]
    runs = [old, *[run(i, 50, grades=grades) for i in range(2, 7)]]
    found = weak_spots.WeakInput(runs, chart())
    assert [(b.bar_index, b.score) for b in weak_spots.weak_bars(found)] == [(1, 0), (2, 50)]
    weakest = weak_spots.weak_section(found)
    assert (weakest.section.name, weakest.score) == ("B", 25)
    assert [d.drum for d in weak_spots.weak_drums(runs)] == ["kick", "snare"]


def test_suggestions():
    weakest = weak_spots.SectionScore(Section("Bridge", 4, 7), 58.0)
    found = suggestions.suggest(suggestions.SuggestionInput(92, 90, 100, weakest))
    assert [s.kind for s in found] == ["loop", "faster", "retry"]
    assert found[0].bar_range == BarRange(4, 7) and found[1].bpm == 95
    full = suggestions.suggest(suggestions.SuggestionInput(99, 100, 100, None))
    assert [s.kind for s in full] == ["retry"]
