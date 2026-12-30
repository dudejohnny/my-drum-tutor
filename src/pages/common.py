from dataclasses import make_dataclass

from src.chart.midi_writer import PlayedHit, Recording, write_hits
from src.context import Route
from src.store import users
from src.ui.dialogs import PathRequest, ask_save_path
from src.ui.header import DeviceView, HeaderSetup, UserView, make_header

ExportedPlaying = make_dataclass(
    "ExportedPlaying", ["title", "bpm", "hits"], frozen=True, slots=True
)


def device_view(context):
    devices = context.devices
    status = devices.midi_status()
    source = context.profile.input().source
    if source != "keyboard" and status.connected:
        return DeviceView(f"{status.name} · MIDI in", True)
    if source == "midi":
        return DeviceView("No MIDI device", False)
    return DeviceView("Computer keyboard", True)


def user_view(context):
    return UserView(users.list_users(context.profile.database), context.profile.user())


def switch_user(context, user):
    context.profile.switch_user(user)
    context.refresh()


def page_header(context, title, subtitle="", *, back=None):
    header = make_header(
        HeaderSetup(
            context.theme(),
            title,
            subtitle,
            back or (lambda: context.go(Route("catalog"))),
            lambda user: switch_user(context, user),
            lambda: context.go(Route("settings")),
        )
    )
    header.show_user(user_view(context))
    header.show_device(device_view(context))
    return header


def export_playing(context, exported_playing):
    title = exported_playing.title
    if not exported_playing.hits:
        context.shell.toast("Play something first: there are no hits to save.")
        return
    path = ask_save_path(
        PathRequest(context.shell.window, "Save my playing", "MIDI (*.mid)", f"{title}.mid")
    )
    if path:
        hits = [
            PlayedHit(max(h.at, 0.0), h.drum, h.velocity or 90) for h in exported_playing.hits
        ]
        path.write_bytes(write_hits(Recording(title, exported_playing.bpm, hits)))
        context.shell.toast(f"Saved {path.name}")
