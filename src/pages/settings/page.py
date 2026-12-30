from dataclasses import make_dataclass

SettingsPage = make_dataclass(
    "SettingsPage",
    ["screen", "subtitle", ("reset", object, None)],
    frozen=True,
    slots=True,
)
