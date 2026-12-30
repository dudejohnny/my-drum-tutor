from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from src.context import Route
from src.inputs.model import Press, Stroke
from src.inputs.presets import ALESIS
from tests.support.play import shows, toast_text


def buttons(harness):
    QApplication.processEvents()
    found = harness.screen().widget.findChildren(QPushButton)
    return [button for button in found if button.isVisible()]


def learn(harness, drum):
    next(b for b in buttons(harness) if b.accessibleName() == f"learn {drum}").click()


def hit(harness, source, code, velocity=90):
    devices = harness.context.devices
    devices.presses.append(Press(source, code, velocity, devices.engine.now()))
    harness.run(0.05)


def test_learn_binds_a_pad_and_a_key_and_swaps_used_keys(harness):
    harness.context.go(Route("settings"))
    learn(harness, "snare")
    hit(harness, "midi", 31)
    assert harness.context.devices.mapping().pitches[31] == "snare"
    profile = harness.context.profile
    assert profile.input().presets[0].name == "General MIDI (changed)"
    learn(harness, "snare")
    QTest.keyClick(harness.screen().widget, Qt.Key.Key_B)
    harness.run(0.05)
    keys = harness.context.devices.mapping().keys
    assert (keys["B"], keys["F"]) == ("snare", "kick")


def test_a_reserved_key_is_refused_with_a_message(harness):
    harness.context.go(Route("settings"))
    learn(harness, "kick")
    harness.screen().actions["play"]()
    assert "Space is used by the app" in toast_text(harness)
    assert harness.context.devices.mapping().keys["B"] == "kick"


def test_a_chosen_preset_is_remembered_for_the_device(harness):
    harness.context.go(Route("settings"))
    from PySide6.QtWidgets import QComboBox

    combos = harness.screen().widget.findChildren(QComboBox)
    picker = next(c for c in combos if c.findText(ALESIS.name) >= 0)
    index = picker.findText(ALESIS.name)
    picker.setCurrentIndex(index)
    picker.activated.emit(index)
    assert harness.context.devices.mapping().pitches == ALESIS.pitches
    harness.context.go(Route("catalog"))
    harness.context.devices.reload()
    assert harness.context.devices.mapping().pitches == ALESIS.pitches


def test_velocity_calibration_sets_the_kit_ranges(harness):
    harness.context.go(Route("settings"))
    harness.press("Calibrate…", nth=1)
    for velocities in [(20, 24), (70, 76), (118, 124)]:
        for velocity in velocities:
            hit(harness, "midi", 38, velocity)
        harness.press("Next")
    device = harness.context.devices.midi_name() or ""
    ranges = harness.context.profile.kit_ranges()[device]
    assert (ranges.ghost_max, ranges.accent_min) == (47, 97)


def test_timing_calibration_measures_the_delay(harness):
    harness.context.go(Route("settings"))
    harness.press("Calibrate…")
    engine = harness.context.devices.engine
    harness.until(lambda: engine.segments and engine.segments[-1].rolling)
    segment = engine.segments[-1]
    start = (segment.frame - segment.run_frame) / engine.rate()
    waiting = [start + beat * 0.6 + 0.03 for beat in range(12)]

    def done():
        while waiting and waiting[0] <= engine.now():
            stroke = Stroke("midi", "snare", 90, waiting.pop(0))
            harness.context.devices.strokes.append(stroke)
        return harness.context.profile.calibrations() != {}

    harness.until(done, limit=60)
    [seconds] = harness.context.profile.calibrations().values()
    assert abs(seconds - 0.03) < 0.004
    assert shows(harness, "For midi input") or shows(harness, "For keyboard input")
