from src.context import Route
from src.store import users
from src.ui.header import DeviceView, HeaderSetup, UserView, make_header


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
