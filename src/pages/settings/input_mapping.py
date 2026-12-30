from dataclasses import replace
from functools import partial

from src.chart.drums import DRUMS
from src.chart.model import Thresholds
from src.context import Route
from src.inputs.mapping import (
    SHORTCUTS,
    bind_key,
    bind_pitch,
    drum_for,
    key_of,
    pitches_of,
    unbind_pitch,
)
from src.inputs.midi_device import list_devices
from src.inputs.presets import BUILT_IN, Preset
from src.judging.calibration import VelocitySamples, velocity_ranges
from src.pages.calibrating import make_calibrating
from src.pages.settings.page import SettingsPage
from src.store.model import InputSettings
from src.ui.dialogs import TextRequest, ask_text
from src.ui.settings.input import (
    DrumRow,
    InputSetup,
    InputView,
    make_input,
)
from src.ui.widgets import Screen

STEPS = ["soft", "medium", "hard"]
RESERVED = "{} is used by the app. Choose a letter, a digit or a punctuation key."


def open_page(context, reload):
    profile, devices = context.profile, context.devices
    learning = None
    velocity_step = None
    samples = {step: [] for step in STEPS}
    devices.presses.clear()

    def input_settings():
        return profile.input()

    def save(changed):
        profile.save_input(changed)
        devices.reload()

    def every_preset():
        return [*BUILT_IN, *input_settings().presets]

    def preset_name():
        mapping = devices.mapping()
        chosen = input_settings().preset_by_device.get(devices.midi_name() or "")
        same = [p.name for p in every_preset() if p.pitches == mapping.pitches]
        return chosen if chosen in same or not same else same[0]

    def stored(preset):
        current = input_settings()
        others = [p for p in current.presets if p.name != preset.name]
        by_device = current.preset_by_device | {devices.midi_name() or "": preset.name}
        save(replace(current, presets=[*others, preset], preset_by_device=by_device))

    def save_pitches(mapping):
        name = preset_name()
        custom = next((p for p in input_settings().presets if p.name == name), None)
        if custom is None:
            name = f"{name} (changed)"
        stored(Preset(name, mapping.pitches, False))

    def save_keys(mapping):
        save(replace(input_settings(), keys=mapping.keys))

    def view():
        mapping = devices.mapping()
        status = devices.midi_status()
        source = input_settings().source
        key = devices.calibration_key("keyboard" if source == "keyboard" else "midi")
        offset = profile.calibrations().get(key)
        offset_text = f"For {key.source} input, {key.sound} sound, {key.output} output"
        if offset is None:
            offset_text = f"Not calibrated. {offset_text}."
        if status.connected:
            text = "Connected · receiving" if status.last_moment else "Connected"
        else:
            text = "No MIDI device connected"
        thresholds = profile.kit_ranges().get(devices.midi_name() or "", Thresholds())
        return InputView(
            source=source,
            devices=list_devices(),
            device=input_settings().device,
            status=text,
            connected=status.connected,
            presets=[p.name for p in every_preset()],
            preset=preset_name(),
            rows=[
                DrumRow(drum, key_of(mapping, drum.name), pitches_of(mapping, drum.name))
                for drum in DRUMS
            ],
            learning=learning,
            offset=offset or 0.0,
            offset_text=offset_text,
            calibrating=calibrating.running(),
            sound=devices.drum_sound("midi"),
            thresholds=thresholds,
            velocity_step=velocity_step,
        )

    def show():
        screen.show(view())

    def learn(drum):
        nonlocal learning, velocity_step
        learning, velocity_step = drum, None
        devices.presses.clear()
        show()

    def cancel():
        nonlocal learning, velocity_step
        learning, velocity_step = None, None
        calibrating.stop()
        show()

    def source_chosen(source):
        save(replace(input_settings(), source=source))
        show()

    def device_chosen(name):
        save(replace(input_settings(), device=name))
        show()

    def preset_chosen(name):
        current = input_settings()
        by_device = current.preset_by_device | {devices.midi_name() or "": name}
        save(replace(current, preset_by_device=by_device))
        show()

    def save_preset():
        name = ask_text(TextRequest(screen.widget, "Save preset", "Name", preset_name()))
        if not name:
            return
        if any(p.name == name for p in BUILT_IN):
            context.shell.toast("That name belongs to a built-in preset.")
            return
        stored(Preset(name, devices.mapping().pitches, False))
        show()

    def unbind(pitch):
        save_pitches(unbind_pitch(devices.mapping(), pitch))
        show()

    def set_offset(seconds, *, source=None):
        source = source or input_settings().source
        key = devices.calibration_key("keyboard" if source == "keyboard" else "midi")
        profile.save_calibrations(profile.calibrations() | {key: round(seconds, 4)})

    def offset_typed(seconds):
        set_offset(seconds)
        show()

    def calibrated(outcome, source):
        if outcome.problem:
            context.shell.toast(outcome.problem)
        else:
            set_offset(outcome.value, source=source)
            context.shell.toast(f"Calibrated: {outcome.value * 1000:+.0f} ms")
        show()

    def calibrate():
        calibrating.start()
        show()

    def sound_chosen(sound):
        current = input_settings()
        by_device = current.drum_sound_by_device | {devices.midi_name() or "": sound}
        save(replace(current, drum_sound_by_device=by_device))
        show()

    def start_velocity():
        nonlocal velocity_step, learning
        velocity_step, learning = STEPS[0], None
        for found in samples.values():
            found.clear()
        devices.presses.clear()
        show()

    def next_step():
        nonlocal velocity_step
        position = STEPS.index(velocity_step) + 1
        if position < len(STEPS):
            velocity_step = STEPS[position]
        else:
            velocity_step = None
            outcome = velocity_ranges(VelocitySamples(*samples.values()))
            if outcome.problem:
                context.shell.toast(outcome.problem)
            else:
                ranges = profile.kit_ranges() | {devices.midi_name() or "": outcome.value}
                profile.save_kit_ranges(ranges)
        show()

    def pressed(press):
        nonlocal learning
        mapping = devices.mapping()
        if learning:
            drum, learning = learning, None
            if press.source == "keyboard":
                save_keys(bind_key(mapping, drum=drum, key=press.code))
            else:
                save_pitches(bind_pitch(mapping, drum=drum, pitch=press.code))
            show()
            screen.hit(drum, press.velocity or 100)
            return
        if velocity_step and press.velocity is not None:
            samples[velocity_step].append(press.velocity)
        drum = drum_for(mapping, press)
        if drum:
            screen.hit(drum, press.velocity or 100)

    def frame(tick):
        while devices.presses:
            pressed(devices.presses.popleft())
        screen.frame(tick.elapsed)
        if calibrating.running():
            calibrating.frame(tick)
            screen.progress(calibrating.progress())

    def reset():
        profile.save_input(InputSettings(presets=input_settings().presets))
        profile.save_calibrations({})
        profile.save_kit_ranges({})
        devices.reload()
        reload()

    def reserved(keys):
        if learning:
            context.shell.toast(RESERVED.format(keys))

    screen = make_input(
        InputSetup(
            theme=context.theme(),
            on_source=source_chosen,
            on_device=device_chosen,
            on_preset=preset_chosen,
            on_save_preset=save_preset,
            on_key=learn,
            on_learn=learn,
            on_unbind=unbind,
            on_offset=offset_typed,
            on_calibrate=calibrate,
            on_sound=sound_chosen,
            on_velocity=start_velocity,
            on_next=next_step,
            on_cancel=cancel,
        )
    )
    calibrating = make_calibrating(context, calibrated)
    show()
    actions = {
        shortcut.action: partial(reserved, shortcut.keys)
        for shortcut in SHORTCUTS
        if shortcut.action not in ("back", "settings", "full_screen", "full_screen_2")
    }
    actions["back"] = lambda: cancel() if learning else context.go(Route("catalog"))
    return SettingsPage(
        Screen(screen.widget, frame=frame, actions=actions, close=calibrating.stop),
        "Choose how you play and which pad or key triggers each drum.",
        reset,
    )
