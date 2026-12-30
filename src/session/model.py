from dataclasses import make_dataclass

PracticeOptions = make_dataclass(
    "PracticeOptions",
    [
        "chart",
        "rate",
        ("strictness", str, "standard"),
        ("grades_dynamics", bool, True),
        ("count_in", int, 1),
        ("loop_count_in", bool, False),
    ],
    frozen=True,
    slots=True,
)
RunPlan = make_dataclass(
    "RunPlan",
    [
        "chart",
        "bar_range",
        "bpm",
        "start_bar",
        "loops",
        "gap_bars",
        "count_in",
        "mode",
        "rate",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
Place = make_dataclass("Place", ["pass_index", "tick"], frozen=True, slots=True)
TimelineInput = make_dataclass(
    "TimelineInput", ["run_plan", "start_at"], frozen=True, slots=True
)
CountInInput = make_dataclass(
    "CountInInput", ["run_plan", "start_at", "run_seconds"], frozen=True, slots=True
)
CountBeat = make_dataclass("CountBeat", ["number", "of"], frozen=True, slots=True)
Practice = make_dataclass(
    "Practice",
    [
        "options",
        "phase",
        "bpm",
        ("mode", str, "play"),
        ("loop", object, None),
        ("start_bar", int, 0),
        ("run_plan", object, None),
        ("judging", object, None),
        ("run_at", float, 0.0),
        ("start_at", float, 0.0),
        ("passes", tuple, ()),
        ("trainer", object, None),
        ("hits", tuple, ()),
        ("played_seconds", float, 0.0),
        ("message", str, None),
    ],
    frozen=True,
    slots=True,
)
TempoLimits = make_dataclass("TempoLimits", ["low", "high"], frozen=True, slots=True)
PassScore = make_dataclass("PassScore", ["pass_index", "score"], frozen=True, slots=True)
FrameInput = make_dataclass(
    "FrameInput",
    ["run_at", "elapsed", "settle", "hits", "backing_ready", "lost_device"],
    frozen=True,
    slots=True,
    kw_only=True,
)
Advance = make_dataclass(
    "Advance",
    ["practice", ("commands", tuple, ()), ("saves", tuple, ())],
    frozen=True,
    slots=True,
)
Prepare = make_dataclass("Prepare", ["bpm"], frozen=True, slots=True)
StartEngine = make_dataclass("StartEngine", ["run_plan", "start_at"], frozen=True, slots=True)
HaltEngine = make_dataclass("HaltEngine", [], frozen=True, slots=True)
SaveRun = make_dataclass("SaveRun", ["practice"], frozen=True, slots=True)
SavePracticeTime = make_dataclass("SavePracticeTime", ["seconds"], frozen=True, slots=True)
RecordRequest = make_dataclass(
    "RecordRequest",
    ["practice", "user_id", "song_id", "source", "device", "started_at"],
    frozen=True,
    slots=True,
    kw_only=True,
)
