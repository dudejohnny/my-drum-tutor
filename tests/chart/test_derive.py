from dataclasses import replace

import pytest

from src.chart import checks, derive
from src.chart.model import (
    Bar,
    Fix,
    RawNote,
    Section,
    Source,
    Sticking,
    Thresholds,
    level_for,
)


def source_of(*raw, stickings=(), warnings=()):
    notes = [RawNote(f"{tick}:{pitch}", tick, pitch, velocity) for tick, pitch, velocity in raw]
    return Source(
        title="",
        bpm=120.0,
        bars=[Bar(0, 0, 3840, 4, 4)],
        raw_notes=notes,
        backing_notes=[],
        sections=[Section("Song", 0, 0)],
        parts=[],
        part=None,
        stickings=list(stickings),
        warnings=list(warnings),
    )


def chart_of(source, **changes):
    return derive.derive(source, replace(derive.default_recipe(source), **changes))


def test_thresholds_give_levels_and_can_be_switched_off():
    source = source_of((0, 38, 40), (960, 38, 41), (1920, 38, 105))
    assert [n.level for n in chart_of(source).notes] == ["ghost", "normal", "accent"]
    off = chart_of(source, thresholds=Thresholds(enabled=False))
    assert [n.level for n in off.notes] == ["normal"] * 3 and not off.has_dynamics
    assert level_for(Thresholds(ghost_max=10, accent_min=20), 15) == "normal"


def test_mapping_overrides_drops_and_reports_unmapped_pitches():
    source = source_of((0, 56, 90), (960, 38, 90), (1920, 57, 90))
    assert [n.drum for n in chart_of(source).notes] == ["snare"]
    mapped = chart_of(source, mapping={56: "ride_bell", 38: None})
    assert [n.drum for n in mapped.notes] == ["ride_bell"]
    found = derive.unmapped(source, derive.default_recipe(source))
    assert [(u.pitch, u.name, u.suggestion) for u in found] == [
        (56, "Cowbell", None),
        (57, "Crash cymbal 2", "crash"),
    ]


def test_two_pitches_of_one_drum_on_a_tick_keep_the_louder():
    notes = chart_of(source_of((0, 36, 50), (0, 35, 120))).notes
    assert [(n.id, n.level) for n in notes] == [("0:35", "accent")]


@pytest.mark.parametrize(("count", "name"), [(2, "flam"), (3, "drag"), (4, "drag")])
def test_grace_notes_before_a_main_note(count, name):
    raw = [(960 - 60 * i, 38, 40) for i in range(count)]
    [note] = chart_of(source_of(*sorted(raw))).notes
    assert (note.ornament, note.tick, note.span) == (name, 960, 60 * (count - 1))


def test_written_thirty_seconds_are_never_graces():
    notes = chart_of(source_of((0, 38, 90), (120, 38, 90))).notes
    assert [n.ornament for n in notes] == ["none", "none"]


def test_fast_notes_on_one_drum_are_a_roll():
    [note] = chart_of(source_of(*[(i * 80, 38, 90) for i in range(8)])).notes
    assert (note.ornament, note.tick, note.span) == ("roll", 0, 560)


def test_kick_notes_close_together_are_not_a_flam():
    assert len(chart_of(source_of((0, 36, 90), (60, 36, 90))).notes) == 2


@pytest.mark.parametrize(
    ("fix", "expected"),
    [
        (Fix("960:38", "delete", None), [("0:36", "kick", "normal", None)]),
        (
            Fix("960:38", "drum", "tom_1"),
            [("0:36", "kick", "normal", None), ("960:38", "tom_1", "normal", "R")],
        ),
        (
            Fix("960:38", "level", "ghost"),
            [("0:36", "kick", "normal", None), ("960:38", "snare", "ghost", "R")],
        ),
        (
            Fix("960:38", "sticking", "L"),
            [("0:36", "kick", "normal", None), ("960:38", "snare", "normal", "L")],
        ),
    ],
)
def test_each_fix_applies_and_undoes(fix, expected):
    source = source_of((0, 36, 90), (960, 38, 90), stickings=[Sticking("960:38", "R")])
    recipe = derive.default_recipe(source)
    fixed = derive.add_fix(recipe, fix)
    chart = derive.derive(source, fixed)
    assert [(n.id, n.drum, n.level, n.sticking) for n in chart.notes] == expected
    assert derive.undo_fix(fixed, fix) == recipe


def test_plain_gives_the_grace_notes_back_and_undoes():
    source = source_of((900, 38, 40), (960, 38, 90))
    recipe = derive.add_fix(derive.default_recipe(source), Fix("960:38", "plain", None))
    assert [n.tick for n in derive.derive(source, recipe).notes] == [900, 960]
    undone = derive.undo_fix(recipe, recipe.fixes[0])
    assert [n.ornament for n in derive.derive(source, undone).notes] == ["flam"]


def test_a_later_fix_of_one_kind_replaces_the_earlier():
    recipe = derive.default_recipe(source_of((0, 36, 90)))
    for level in ["ghost", "accent"]:
        recipe = derive.add_fix(recipe, Fix("0:36", "level", level))
    assert [fix.value for fix in recipe.fixes] == ["accent"]


def test_checks_point_out_problems_without_changing_the_chart():
    source = source_of(
        (0, 38, 90),
        (0, 42, 90),
        (0, 49, 90),
        (960, 56, 90),
        (1920, 42, 90),
        (1980, 42, 90),
        warnings=["The tempo changes."],
    )
    chart = chart_of(source)
    found = checks.checks(source, chart)
    texts = [check.text for check in found]
    assert texts[0] == "The tempo changes."
    assert any("3 hand notes at once" in text for text in texts)
    assert any("faster than 32nds" in text for text in texts)
    assert any("Cowbell" in text for text in texts)
    assert len(chart.notes) == 5
    delete = next(check for check in found if "hand notes" in check.text).fixes[0]
    assert delete.action == "delete"


def test_drums_found_lists_each_drum_once():
    chart = chart_of(source_of((0, 36, 90), (960, 36, 90), (960, 38, 90)))
    assert [(d.drum, d.count) for d in derive.drums_found(chart)] == [("kick", 2), ("snare", 1)]
