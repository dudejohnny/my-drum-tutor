from dataclasses import make_dataclass

from src.context import Route

SettingsPage = make_dataclass(
    "SettingsPage",
    ["screen", "subtitle", ("reset", object, None)],
    frozen=True,
    slots=True,
)


def leave_settings(context):
    context.go(context.memory.settings_return or Route("catalog"))
