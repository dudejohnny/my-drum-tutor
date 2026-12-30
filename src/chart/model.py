from dataclasses import make_dataclass

TICKS = 960

Bar = make_dataclass(
    "Bar", ["index", "start", "length", "numerator", "denominator"], frozen=True, slots=True
)
Section = make_dataclass("Section", ["name", "first_bar", "last_bar"], frozen=True, slots=True)
RawNote = make_dataclass(
    "RawNote", ["id", "tick", "pitch", "velocity"], frozen=True, slots=True
)
BackingNote = make_dataclass(
    "BackingNote",
    ["tick", "length", "pitch", "velocity", "program", "channel"],
    frozen=True,
    slots=True,
)
Part = make_dataclass(
    "Part", ["track", "channel", "name", "note_count"], frozen=True, slots=True
)
Sticking = make_dataclass("Sticking", ["note_id", "hand"], frozen=True, slots=True)
Source = make_dataclass(
    "Source",
    [
        "title",
        "bpm",
        "bars",
        "raw_notes",
        "backing_notes",
        "sections",
        "parts",
        "part",
        "stickings",
        "warnings",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
ReadRequest = make_dataclass(
    "ReadRequest", ["data", ("part", object, None)], frozen=True, slots=True
)
Thresholds = make_dataclass(
    "Thresholds",
    [("ghost_max", int, 40), ("accent_min", int, 105), ("enabled", bool, True)],
    frozen=True,
    slots=True,
)
Fix = make_dataclass("Fix", ["note_id", "action", "value"], frozen=True, slots=True)
Recipe = make_dataclass(
    "Recipe", ["mapping", "thresholds", "sections", "fixes"], frozen=True, slots=True
)
Note = make_dataclass(
    "Note",
    ["id", "tick", "drum", "level", "sticking", "ornament", "span"],
    frozen=True,
    slots=True,
)
Chart = make_dataclass(
    "Chart",
    ["bpm", "bars", "notes", "sections", "has_dynamics"],
    frozen=True,
    slots=True,
)
UnmappedPitch = make_dataclass(
    "UnmappedPitch", ["pitch", "name", "count", "suggestion"], frozen=True, slots=True
)
Check = make_dataclass("Check", ["bar_index", "text", "fixes"], frozen=True, slots=True)
BarRange = make_dataclass("BarRange", ["first", "last"], frozen=True, slots=True)

LEVELS = ["ghost", "normal", "accent"]


def level_for(thresholds, velocity):
    if not thresholds.enabled:
        return "normal"
    if velocity <= thresholds.ghost_max:
        return "ghost"
    return "accent" if velocity >= thresholds.accent_min else "normal"


def bar_end(bar):
    return bar.start + bar.length
