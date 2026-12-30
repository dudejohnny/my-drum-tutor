from collections import Counter
from dataclasses import make_dataclass, replace

from src.chart.derive import add_fix, derive, undo_fix, unmapped
from src.chart.drums import DRUM_BY_NAME, DRUMS, WRITE_PITCHES
from src.chart.midi_reader import read_midi
from src.chart.model import LEVELS, ReadRequest
from src.chart.timing import bar_at
from src.store import songs

Draft = make_dataclass(
    "Draft",
    ["details", "source", "chart", "data", ("audio_source", object, None)],
    frozen=True,
    slots=True,
)
FieldChange = make_dataclass("FieldChange", ["name", "value"], frozen=True, slots=True)
DrumRow = make_dataclass("DrumRow", ["label", "pitches", "count"], frozen=True, slots=True)
UnmappedRow = make_dataclass(
    "UnmappedRow", ["pitch", "name", "count", "drum", "suggestion"], frozen=True, slots=True
)
FixRow = make_dataclass("FixRow", ["fix", "text"], frozen=True, slots=True)

FIX_WORDS = {"delete": "deleted", "plain": "plain note"}


def drafted(draft):
    chart = derive(draft.source, draft.details.recipe)
    details = songs.describe(draft.details, draft.source, chart)
    return replace(draft, chart=chart, details=details)


def with_recipe(draft, recipe):
    return drafted(replace(draft, details=replace(draft.details, recipe=recipe)))


def changed(draft, field_change):
    details, recipe = draft.details, draft.details.recipe
    value = field_change.value
    match field_change.name:
        case "title" | "artist" | "difficulty" | "tags" | "backing_kind":
            return replace(draft, details=replace(details, **{field_change.name: value}))
        case "part":
            source = read_midi(ReadRequest(draft.data, value)).value
            return drafted(
                replace(draft, source=source, details=replace(details, part=source.part))
            )
        case "ghost_max" | "accent_min" | "enabled":
            thresholds = replace(recipe.thresholds, **{field_change.name: value})
            return with_recipe(draft, replace(recipe, thresholds=thresholds))
        case "mapping":
            mapping = recipe.mapping | {value.pitch: value.drum}
            return with_recipe(draft, replace(recipe, mapping=mapping))
        case "fix":
            return with_recipe(draft, add_fix(recipe, value))
        case "undo":
            return with_recipe(draft, undo_fix(recipe, value))
        case "undo_all":
            return with_recipe(draft, replace(recipe, fixes=[]))
        case "sections":
            return with_recipe(draft, replace(recipe, sections=value))


def pitch_of(note):
    return int(note.id.split(":")[1])


def drum_rows(chart):
    counts = Counter(note.drum for note in chart.notes)
    pitches = {}
    for note in chart.notes:
        pitches.setdefault(note.drum, set()).add(pitch_of(note))
    for drum in DRUMS:
        if counts[drum.name]:
            text = ", ".join(str(p) for p in sorted(pitches[drum.name]))
            yield DrumRow(drum.label, text or str(WRITE_PITCHES[drum.name]), counts[drum.name])


def unmapped_rows(draft):
    mapping = draft.details.recipe.mapping
    for pitch in unmapped(draft.source, draft.details.recipe):
        yield UnmappedRow(
            pitch.pitch, pitch.name, pitch.count, mapping.get(pitch.pitch), pitch.suggestion
        )


def level_counts(chart):
    counts = Counter(note.level for note in chart.notes)
    return " · ".join(f"{counts[level]} {level}" for level in LEVELS)


def fix_rows(draft):
    recipe = draft.details.recipe
    base = derive(draft.source, replace(recipe, fixes=[]))
    notes = {note.id: note for note in base.notes}
    for fix in recipe.fixes:
        note = notes.get(fix.note_id)
        if note is None:
            yield FixRow(fix, f"A change to a note that is no longer there ({fix.action})")
            continue
        bar = bar_at(base.bars, note.tick).index
        match fix.action:
            case "drum":
                words = f"now {DRUM_BY_NAME[fix.value].label}"
            case "level":
                words = fix.value
            case "sticking":
                words = f"sticking {fix.value}" if fix.value else "no sticking"
            case _:
                words = FIX_WORDS[fix.action]
        yield FixRow(fix, f"Bar {bar + 1}, {DRUM_BY_NAME[note.drum].label}: {words}")
