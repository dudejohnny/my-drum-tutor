from dataclasses import replace

from src.audio.model import Buses, DrumRequest, Strike
from src.audio.output_device import list_outputs
from src.pages.settings.page import SettingsPage
from src.ui.settings.audio import AudioSetup, AudioView, Volume, make_audio

VOLUMES = {
    "backing": "Backing",
    "drums": "Song drums",
    "hits": "Your hits",
    "click": "Metronome",
}


def open_page(context, reload):
    profile, devices, engine = context.profile, context.devices, context.devices.engine

    def view():
        audio = profile.audio()
        return AudioView(
            [output.name for output in list_outputs()],
            audio.output,
            [
                Volume(name, title, round(getattr(audio.buses, name) * 100))
                for name, title in VOLUMES.items()
            ],
            list(context.plugs.kits),
            audio.kit,
            list(context.plugs.clicks),
            audio.click,
        )

    def save(**values):
        profile.save_audio(replace(profile.audio(), **values))

    def show():
        screen.show(view())

    def output(name):
        save(output=name)
        outcome = devices.switch_output(name)
        if outcome.problem:
            context.shell.toast(outcome.problem)
        show()

    def test():
        pcm = devices.drum_pcm(DrumRequest("snare", engine.rate()))
        engine.send(Strike(pcm, profile.audio().buses.hits))

    def volume(name, percent):
        buses = replace(profile.audio().buses, **{name: percent / 100})
        save(buses=buses)

    def kit(name):
        save(kit=name)
        devices.reload()
        show()

    def click(name):
        save(click=name)
        show()

    def reset():
        save(output=None, buses=Buses(), kit="acoustic", click="wood")
        devices.switch_output(None)
        devices.reload()
        reload()

    screen = make_audio(AudioSetup(output, test, volume, kit, click))
    show()
    return SettingsPage(screen, "Where the app plays, how loud, and with which sounds.", reset)
