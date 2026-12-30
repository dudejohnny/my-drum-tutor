from dataclasses import make_dataclass

Windows = make_dataclass("Windows", ["on_time", "late"], frozen=True, slots=True)
STRICTNESS = {
    "relaxed": Windows(0.060, 0.180),
    "standard": Windows(0.040, 0.140),
    "strict": Windows(0.025, 0.100),
}
Target = make_dataclass(
    "Target",
    ["note_id", "pass_index", "at", "drum", "level", "ornament", "span"],
    frozen=True,
    slots=True,
)
Grade = make_dataclass(
    "Grade", ["target", "state", "offset", "velocity"], frozen=True, slots=True
)
Extra = make_dataclass(
    "Extra", ["at", "drum", "pass_index", "velocity", "moment"], frozen=True, slots=True
)
Hit = make_dataclass(
    "Hit", ["at", "drum", "velocity", "level", "moment"], frozen=True, slots=True
)
JudgeSetup = make_dataclass(
    "JudgeSetup", ["targets", "windows", "grades_dynamics"], frozen=True, slots=True
)
GridSetup = make_dataclass("GridSetup", ["step", "windows"], frozen=True, slots=True)
Judging = make_dataclass(
    "Judging",
    ["setup", "grades", "extras", "streak", "best_streak", "last"],
    frozen=True,
    slots=True,
)
Last = make_dataclass("Last", ["drum", "offset", "state"], frozen=True, slots=True)

PLAYED_STATES = ["on_time", "early", "late", "soft", "loud"]
