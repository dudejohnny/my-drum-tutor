from dataclasses import make_dataclass

from src.chart.midi_writer import PlayedHit, Recording, write_hits
from src.context import Route
from src.session.player import PlayerSetup, open_player
from src.store import users
from src.ui.chart_view import ChartData
from src.ui.dialogs import PathRequest, ask_save_path
from src.ui.header import DeviceView, HeaderSetup, UserView, make_header

PlayRequest = make_dataclass(
    "PlayRequest",
    [
        "loaded_song",
        "practice_options",
        "save_run",
        "save_time",
        ("audio_settings", object, None),
    ],
    frozen=True,
    slots=True,
)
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


def page_header(context, title, subtitle="", *, back=None, open_settings=None):
    header = make_header(
        HeaderSetup(
            context.theme(),
            title,
            subtitle,
            back or (lambda: context.go(Route("catalog"))),
            lambda user: switch_user(context, user),
            open_settings or (lambda: context.go(Route("settings"))),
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


def chart_data_for(context, chart):
    preferences = context.profile.preferences()
    return ChartData(
        chart=chart,
        line_shapes=context.plugs.notations[preferences.notation_style],
        style=preferences.notation_style,
        bars_per_line=preferences.bars_per_line,
        notation_scale=preferences.notation_scale,
        show_sticking=preferences.show_sticking,
    )


def player_for(context, play_request):
    devices, loaded = context.devices, play_request.loaded_song
    return open_player(
        PlayerSetup(
            engine=devices.engine,
            worker=devices.worker,
            loaded_song=loaded,
            practice_options=play_request.practice_options,
            render=context.plugs.backings[loaded.details.backing_kind],
            drum_pcm=devices.drum_pcm,
            click_pcm=devices.click_pcm,
            audio_settings=play_request.audio_settings or context.profile.audio,
            calibration=devices.calibration,
            level_of=devices.level_of,
            save_run=play_request.save_run,
            save_time=play_request.save_time,
            lost_device=devices.watch(),
        )
    )
