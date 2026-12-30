import rtmidi2

from src.inputs.model import InputPort, InputStatus, Press
from src.outcome import Outcome

NOTE_ON = 0x90
MIDI_ERRORS = (RuntimeError, ValueError, OSError)
CANNOT_OPEN = "The MIDI device cannot be opened. Close other programs that use it."


def list_devices():
    return list(rtmidi2.get_in_ports())


def press_of(message, moment):
    if len(message) == 3 and message[0] & 0xF0 == NOTE_ON and message[2]:
        return Press("midi", message[1], message[2], moment)


def connect(input_request, on_press):
    wanted = input_request.device
    reader = None
    opened = None
    last_moment = None

    def callback(message, timestamp):
        nonlocal last_moment
        moment = input_request.now()
        press = press_of(message, moment)
        if press:
            last_moment = moment
            on_press(press)

    def drop():
        nonlocal reader, opened
        if reader:
            reader.callback = None
            reader.close_port()
            reader, opened = None, None

    def target():
        ports = list_devices()
        if wanted is None:
            return ports[0] if ports else None
        return wanted if wanted in ports else None

    def poll():
        nonlocal reader, opened
        name = target()
        if reader and opened == name:
            return Outcome(False)
        was = opened
        try:
            drop()
            if name is not None:
                reader = rtmidi2.MidiIn()
                reader.callback = callback
                reader.open_port(list_devices().index(name))
                opened = name
        except MIDI_ERRORS:
            drop()
            return Outcome(False, CANNOT_OPEN)
        return Outcome(opened != was)

    def status():
        return InputStatus(opened or wanted, opened is not None, last_moment)

    poll()
    return Outcome(InputPort(status, poll, drop))
