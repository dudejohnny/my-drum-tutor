from dataclasses import make_dataclass

Route = make_dataclass("Route", ["name", ("argument", object, None)], frozen=True, slots=True)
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
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
