from collections import ChainMap, Counter
from dataclasses import make_dataclass, replace
from operator import attrgetter

from src.chart.drums import CHART_PITCHES, DRUMS, NEAREST, pitch_name
from src.chart.model import (
    Chart,
    Note,
    Recipe,
    Thresholds,
    UnmappedPitch,
    level_for,
)
from src.chart.ornaments import OrnamentInput, recognise

DrumCount = make_dataclass("DrumCount", ["drum", "count"], frozen=True, slots=True)


def default_recipe(source):
    return Recipe({}, Thresholds(), list(source.sections), [])


def mapping_of(recipe):
    return ChainMap(recipe.mapping, CHART_PITCHES)


def mapped_notes(source, recipe):
    mapping = mapping_of(recipe)
    loudest = {}
    for raw in source.raw_notes:
        drum = mapping.get(raw.pitch)
        key = raw.tick, drum
        if drum and (key not in loudest or loudest[key].velocity < raw.velocity):
            loudest[key] = raw
    for (tick, drum), raw in loudest.items():
        level = level_for(recipe.thresholds, raw.velocity)
        yield Note(raw.id, tick, drum, level, None, "none", 0)


def apply_fix(notes_by_id, fix):
    note = notes_by_id.get(fix.note_id)
    if note is None:
        return
    match fix.action:
        case "delete":
            del notes_by_id[fix.note_id]
        case "drum":
            notes_by_id[note.id] = replace(note, drum=fix.value)
        case "level":
            notes_by_id[note.id] = replace(note, level=fix.value)
        case "sticking":
            notes_by_id[note.id] = replace(note, sticking=fix.value or None)


def derive(source, recipe):
    plain = {fix.note_id for fix in recipe.fixes if fix.action == "plain"}
    notes = recognise(OrnamentInput(list(mapped_notes(source, recipe)), source.bpm, plain))
    hands = {sticking.note_id: sticking.hand for sticking in source.stickings}
    notes_by_id = {note.id: replace(note, sticking=hands.get(note.id)) for note in notes}
    for fix in recipe.fixes:
        apply_fix(notes_by_id, fix)
    ordered = sorted(notes_by_id.values(), key=attrgetter("tick", "drum"))
    return Chart(source.bpm, source.bars, ordered, recipe.sections, recipe.thresholds.enabled)


def unmapped(source, recipe):
    counts = Counter(raw.pitch for raw in source.raw_notes if raw.pitch not in CHART_PITCHES)
    return [
        UnmappedPitch(pitch, pitch_name(pitch), count, NEAREST.get(pitch))
        for pitch, count in sorted(counts.items())
    ]


def drums_found(chart):
    counts = Counter(note.drum for note in chart.notes)
    return [DrumCount(drum.name, counts[drum.name]) for drum in DRUMS if counts[drum.name]]


def add_fix(recipe, fix):
    kept = [
        old for old in recipe.fixes if (old.note_id, old.action) != (fix.note_id, fix.action)
    ]
    return replace(recipe, fixes=[*kept, fix])


def undo_fix(recipe, fix):
    return replace(recipe, fixes=[old for old in recipe.fixes if old != fix])
