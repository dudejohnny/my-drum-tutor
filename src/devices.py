from collections import deque
from dataclasses import make_dataclass, replace

from src.audio.engine import EngineSetup, open_engine
from src.audio.model import DrumRequest, OutputRequest, Strike
from src.audio.worker import open_worker
from src.chart.drums import DRUMS
from src.chart.model import Thresholds, level_for
from src.inputs import keyboard, midi_device
from src.inputs.mapping import Mapping, default_keys, drum_for
from src.inputs.model import InputRequest, Stroke
from src.inputs.presets import BUILT_IN, preset_for
from src.outcome import Outcome
from src.session.player import velocity_gain
from src.store.model import CalibrationKey

DeviceSetup = make_dataclass(
    "DeviceSetup",
    ["profile", "plugs", "open_output", "open_fallback"],
    frozen=True,
    slots=True,
)
Devices = make_dataclass(
    "Devices",
    [
        "engine",
        "worker",
        "presses",
        "strokes",
        "mapping",
        "midi_name",
        "midi_status",
        "keyboard_status",
        "reload",
        "poll",
        "calibration",
        "calibration_key",
        "level_of",
        "drum_sound",
        "drum_pcm",
        "click_pcm",
        "output_name",
        "switch_output",
        "watch",
        "close",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)

KEYBOARD_VELOCITY = 100
STALE_SECONDS = 0.5
POLLS_BETWEEN_TRIES = 10
AUDIO_LOST = "The audio output stopped. Reconnect it, or choose another one in Settings."
MIDI_LOST = "The MIDI device was disconnected. Plug it back in to carry on."


def preset_named(input_settings, name):
    every = [*BUILT_IN, *input_settings.presets]
    chosen = input_settings.preset_by_device.get(name or "")
    found = next((preset for preset in every if preset.name == chosen), None)
    return found or preset_for(name or "")


def open_devices(device_setup):
    profile, plugs = device_setup.profile, device_setup.plugs
    engine = open_engine(
        EngineSetup(
            device_setup.open_output,
            device_setup.open_fallback,
            OutputRequest(profile.audio().output, None),
        )
    )
    worker = open_worker()
    presses = deque(maxlen=64)
    strokes = deque(maxlen=256)
    midi_port = None
    mapping = None
    losses = []
    unreported = []
    audio_down = False
    polls_to_wait = 0

    def midi_name():
        return midi_port.status().name if midi_port else profile.input().device

    def build_mapping():
        nonlocal mapping
        input_settings = profile.input()
        keys = input_settings.keys or default_keys()
        mapping = Mapping(keys, preset_named(input_settings, midi_name()).pitches)

    def sound_of(source):
        if source == "keyboard":
            return "app"
        return profile.input().drum_sound_by_device.get(midi_name() or "", "module")

    def drum_pcm(drum_request):
        return plugs.kits[profile.audio().kit](drum_request)

    def click_pcm(click_request):
        return plugs.clicks[profile.audio().click](click_request)

    def strike(stroke):
        pcm = drum_pcm(DrumRequest(stroke.drum, engine.rate()))
        engine.send(Strike(pcm, velocity_gain(stroke.velocity or KEYBOARD_VELOCITY)))

    def on_press(press):
        presses.append(press)
        source = profile.input().source
        drum = drum_for(mapping, press)
        if drum is None or source not in ("both", press.source):
            return
        stroke = Stroke(press.source, drum, press.velocity, press.moment)
        if sound_of(press.source) == "app":
            strike(stroke)
        strokes.append(stroke)

    def input_request():
        return InputRequest(profile.input().device, lambda: engine.now())

    def warm():
        for drum in DRUMS:
            drum_pcm(DrumRequest(drum.name, engine.rate()))

    build_mapping()
    warm()
    keyboard_port = keyboard.connect(input_request(), on_press).value
    midi_port = midi_device.connect(input_request(), on_press).value
    wanted_device = profile.input().device
    build_mapping()

    def reload():
        nonlocal midi_port, wanted_device
        if profile.input().device != wanted_device:
            midi_port.close()
            wanted_device = profile.input().device
            midi_port = midi_device.connect(input_request(), on_press).value
        build_mapping()
        warm()

    def note_loss(message):
        losses.append(message)
        unreported.append(message)

    def check_audio():
        nonlocal audio_down
        if not audio_down and engine.now() - engine.last_callback() > STALE_SECONDS:
            audio_down = True
            note_loss(AUDIO_LOST)

    def reopen_audio():
        nonlocal audio_down, polls_to_wait
        rolling = bool(engine.segments) and engine.segments[-1].rolling
        polls_to_wait = max(0, polls_to_wait - 1)
        if audio_down or (engine.problem() and not rolling and not polls_to_wait):
            switch_output(profile.audio().output)
            audio_down = False
            polls_to_wait = POLLS_BETWEEN_TRIES

    def poll_midi():
        connected = midi_port.status().connected
        outcome = midi_port.poll()
        if outcome.value:
            build_mapping()
        unplugged = connected and not midi_port.status().connected
        if unplugged and profile.input().source != "keyboard":
            note_loss(MIDI_LOST)
        return outcome

    def poll():
        outcome = poll_midi()
        check_audio()
        reopen_audio()
        message = unreported.pop() if unreported else outcome.problem
        unreported.clear()
        return Outcome(outcome.value, message)

    def watch():
        seen = len(losses)

        def lost():
            nonlocal seen
            check_audio()
            if len(losses) == seen:
                return None
            seen = len(losses)
            return losses[-1]

        return lost

    def output_name():
        return profile.audio().output or "default"

    def calibration_key(source):
        return CalibrationKey(source, sound_of(source), output_name())

    def calibration(source):
        return profile.calibrations().get(calibration_key(source), 0.0)

    def level_of(stroke):
        if stroke.velocity is None:
            return None
        thresholds = profile.kit_ranges().get(midi_name() or "", Thresholds())
        return level_for(replace(thresholds, enabled=True), stroke.velocity)

    def switch_output(name):
        outcome = engine.switch(OutputRequest(name, None))
        warm()
        return outcome

    def close():
        keyboard_port.close()
        midi_port.close()
        worker.close()
        engine.close()

    return Devices(
        engine=engine,
        worker=worker,
        presses=presses,
        strokes=strokes,
        mapping=lambda: mapping,
        midi_name=midi_name,
        midi_status=lambda: midi_port.status(),
        keyboard_status=lambda: keyboard_port.status(),
        reload=reload,
        poll=poll,
        calibration=calibration,
        calibration_key=calibration_key,
        level_of=level_of,
        drum_sound=sound_of,
        drum_pcm=drum_pcm,
        click_pcm=click_pcm,
        output_name=output_name,
        switch_output=switch_output,
        watch=watch,
        close=close,
    )
