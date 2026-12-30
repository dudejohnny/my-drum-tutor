from dataclasses import make_dataclass

Route = make_dataclass("Route", ["name", ("argument", object, None)], frozen=True, slots=True)
PracticeRoute = make_dataclass(
    "PracticeRoute",
    [
        "song_id",
        ("mode", str, None),
        ("loop", object, None),
        ("bpm", float, None),
        ("trainer", object, None),
        ("autoplay", bool, False),
        ("editing", bool, False),
    ],
    frozen=True,
    slots=True,
)
Memory = make_dataclass(
    "Memory",
    [
        ("catalog_filter", object, None),
        ("selected_song", str, None),
        ("settings_return", object, None),
    ],
    slots=True,
)
Context = make_dataclass(
    "Context",
    [
        "places",
        "profile",
        "devices",
        "plugs",
        "shell",
        "theme",
        "go",
        "route",
        "refresh",
        "memory",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
