import sys
import time

import pytest
import rtmidi2
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QWidget

from src.chart.drums import DRUMS
from src.inputs import keyboard, mapping, midi_device, presets
from src.inputs.model import InputRequest, Press

MIDI_NAME = "My Drum Tutor test kit"


def test_binding_a_used_key_swaps_the_two():
    bound = mapping.Mapping(mapping.default_keys(), {})
    swapped = mapping.bind_key(bound, drum="kick", key="F")
    assert swapped.keys["F"] == "kick" and swapped.keys["B"] == "snare"
    moved = mapping.bind_key(bound, drum="kick", key="Q")
    assert moved.keys["Q"] == "kick" and "B" not in moved.keys
    assert len(moved.keys) == len(DRUMS)


def test_default_keys_never_clash_with_shortcuts():
    assert all(not mapping.is_reserved(key) for key in mapping.default_keys())
    assert mapping.is_reserved("Space") and mapping.is_reserved("Up")
    with pytest.raises(AssertionError):
        mapping.bind_key(mapping.Mapping({}, {}), drum="kick", key="Space")


def test_pitches_move_between_drums_and_two_kicks_are_allowed():
    bound = mapping.Mapping({}, {36: "kick"})
    bound = mapping.bind_pitch(bound, drum="kick", pitch=35)
    assert mapping.pitches_of(bound, "kick") == [35, 36]
    bound = mapping.bind_pitch(bound, drum="snare", pitch=35)
    assert mapping.pitches_of(bound, "kick") == [36]
    assert mapping.unbind_pitch(bound, 35).pitches == {36: "kick"}
    assert mapping.drum_for(bound, Press("midi", 36, 90, 0)) == "kick"
    assert mapping.drum_for(bound, Press("keyboard", "F", None, 0)) is None


def test_presets_cover_every_drum_and_follow_the_vendor():
    for preset in [presets.ROLAND, presets.YAMAHA, presets.ALESIS]:
        assert set(preset.pitches.values()) == {drum.name for drum in DRUMS}
    assert presets.preset_for("Roland TD-17") is presets.ROLAND
    assert presets.preset_for("DTX drums") is presets.YAMAHA
    assert presets.preset_for("Alesis Nitro") is presets.ALESIS
    assert presets.preset_for("Some keyboard") is presets.GENERAL_MIDI
    assert presets.ROLAND.pitches[40] == "snare_rim"
    assert presets.GENERAL_MIDI.pitches[40] == "snare"


@pytest.fixture(scope="module")
def application():
    return QApplication.instance() or QApplication([])


def press(widget, key, *, modifiers=Qt.KeyboardModifier.NoModifier, repeat=False):
    event = QKeyEvent(QEvent.Type.KeyPress, key, modifiers, "", repeat)
    QApplication.sendEvent(widget, event)


def test_keys_are_filtered(application):
    presses = []
    port = keyboard.connect(InputRequest(None, time.perf_counter), presses.append).value
    window, field = QWidget(), QLineEdit()
    window.show()
    press(window, Qt.Key.Key_F)
    press(window, Qt.Key.Key_F, repeat=True)
    press(window, Qt.Key.Key_J, modifiers=Qt.KeyboardModifier.ControlModifier)
    press(window, Qt.Key.Key_Space)
    press(window, Qt.Key.Key_Semicolon)
    field.show()
    field.activateWindow()
    field.setFocus()
    application.processEvents()
    press(field, Qt.Key.Key_K)
    port.close()
    press(window, Qt.Key.Key_D)
    window.close()
    field.close()
    assert [(p.source, p.code, p.velocity) for p in presses] == [
        ("keyboard", "F", None),
        ("keyboard", ";", None),
    ]


def test_only_note_on_with_velocity_is_a_press():
    assert midi_device.press_of([0x99, 38, 100], 1.0) == Press("midi", 38, 100, 1.0)
    assert midi_device.press_of([0x99, 38, 0], 1.0) is None
    assert midi_device.press_of([0x89, 38, 64], 1.0) is None
    assert midi_device.press_of([0xB9, 4, 90], 1.0) is None


def wait_until(condition):
    until = time.monotonic() + 3
    while not condition() and time.monotonic() < until:
        time.sleep(0.005)
    return condition()


@pytest.mark.skipif(sys.platform != "darwin", reason="virtual MIDI ports need macOS")
def test_a_virtual_port_delivers_hits_and_survives_unplugging():
    presses = []

    def plug():
        out = rtmidi2.MidiOut()
        out.open_virtual_port(MIDI_NAME)
        return out

    kit = plug()
    assert wait_until(lambda: MIDI_NAME in midi_device.list_devices())
    request = InputRequest(MIDI_NAME, time.perf_counter)
    port = midi_device.connect(request, presses.append).value
    assert port.status().connected
    kit.send_noteon(9, 38, 101)
    assert wait_until(lambda: presses)
    assert (presses[0].code, presses[0].velocity) == (38, 101)
    kit.close_port()
    del kit
    assert wait_until(lambda: MIDI_NAME not in midi_device.list_devices())
    assert port.poll().value and not port.status().connected
    kit = plug()
    assert wait_until(lambda: MIDI_NAME in midi_device.list_devices())
    assert port.poll().value and port.status().connected
    kit.send_noteon(9, 36, 64)
    assert wait_until(lambda: len(presses) == 2)
    port.close()
    kit.close_port()
