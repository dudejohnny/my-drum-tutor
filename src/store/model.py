from dataclasses import field, make_dataclass

from src.audio.model import Buses

User = make_dataclass("User", ["id", "name", "color"], frozen=True, slots=True)
Preferences = make_dataclass(
    "Preferences",
    [
        ("strictness", str, "standard"),
        ("interface_scale", int, 100),
        ("notation_scale", int, 100),
        ("bars_per_line", int, 4),
        ("theme", str, "dark"),
        ("notation_style", str, "full"),
        ("show_sticking", bool, True),
        ("loop_count_in", bool, False),
        ("count_in", int, 1),
    ],
    frozen=True,
    slots=True,
)
InputSettings = make_dataclass(
    "InputSettings",
    [
        ("source", str, "both"),
        ("device", str, None),
        ("keys", dict, field(default_factory=dict)),
        ("presets", list, field(default_factory=list)),
        ("preset_by_device", dict, field(default_factory=dict)),
        ("drum_sound_by_device", dict, field(default_factory=dict)),
    ],
    frozen=True,
    slots=True,
)
AudioSettings = make_dataclass(
    "AudioSettings",
    [
        ("output", str, None),
        ("buses", object, field(default_factory=Buses)),
        ("metronome_on", bool, True),
        ("song_drums_on", bool, False),
        ("backing_on", bool, True),
        ("kit", str, "acoustic"),
        ("click", str, "wood"),
    ],
    frozen=True,
    slots=True,
)
CalibrationKey = make_dataclass(
    "CalibrationKey", ["source", "sound", "output"], frozen=True, slots=True
)
WindowPlace = make_dataclass(
    "WindowPlace",
    [
        ("x", int, None),
        ("y", int, None),
        ("width", int, 1440),
        ("height", int, 900),
        ("full_screen", bool, False),
    ],
    frozen=True,
    slots=True,
)
Seeded = make_dataclass("Seeded", [("version", int, 0)], frozen=True, slots=True)
RunRecord = make_dataclass(
    "RunRecord",
    [
        "id",
        "user_id",
        "song_id",
        "started_at",
        "bpm",
        "song_bpm",
        "first_bar",
        "whole",
        "strictness",
        "source",
        "device",
        "score",
        "summary",
        "grades",
        "hits",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
RunQuery = make_dataclass(
    "RunQuery",
    [("user_id", int, None), ("song_id", str, None), ("since", str, None)],
    frozen=True,
    slots=True,
)
SongPreference = make_dataclass(
    "SongPreference",
    ["song_id", ("favourite", bool, False), ("bpm", float, None)],
    frozen=True,
    slots=True,
)
PracticeDay = make_dataclass("PracticeDay", ["day", "seconds"], frozen=True, slots=True)
FreeSession = make_dataclass(
    "FreeSession",
    [
        "id",
        "user_id",
        "started_at",
        "bpm",
        "meter",
        "grid",
        "seconds",
        "hit_count",
        "on_time_share",
        "mean_offset",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
SongDetails = make_dataclass(
    "SongDetails",
    [
        "id",
        ("version", int, 1),
        ("title", str, ""),
        ("artist", str, ""),
        ("difficulty", int, 1),
        ("tags", list, field(default_factory=list)),
        ("built_in", bool, False),
        ("added_at", str, ""),
        ("backing_kind", str, "none"),
        ("audio_name", str, None),
        ("audio_offset", float, 0.0),
        ("part", object, None),
        ("recipe", object, None),
        ("bpm", float, 120.0),
        ("bar_count", int, 0),
        ("seconds", float, 0.0),
        ("meter", str, "4/4"),
    ],
    frozen=True,
    slots=True,
)
SongList = make_dataclass("SongList", ["songs", "problems"], frozen=True, slots=True)
LoadedSong = make_dataclass(
    "LoadedSong", ["details", "source", "chart", "audio_path"], frozen=True, slots=True
)
NewSong = make_dataclass(
    "NewSong", ["details", "data", "audio_source"], frozen=True, slots=True
)
SongRow = make_dataclass(
    "SongRow",
    [
        "id",
        "title",
        "artist",
        "difficulty",
        "bpm",
        "seconds",
        "backing_kind",
        "best",
        "stars",
        "last_played",
        "favourite",
        "built_in",
        "tags",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
