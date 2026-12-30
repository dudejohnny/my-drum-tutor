from dataclasses import make_dataclass, replace
from string import ascii_uppercase, digits

from src.chart.drums import DRUMS

Mapping = make_dataclass("Mapping", ["keys", "pitches"], frozen=True, slots=True)
Shortcut = make_dataclass("Shortcut", ["action", "keys", "label"], frozen=True, slots=True)

SHORTCUTS = [
    Shortcut("play", "Space", "Play or stop"),
    Shortcut("restart", "Home", "Restart from the beginning"),
    Shortcut("tempo_up", "Up", "Tempo up 1 BPM"),
    Shortcut("tempo_down", "Down", "Tempo down 1 BPM"),
    Shortcut("tempo_up_5", "Shift+Up", "Tempo up 5 BPM"),
    Shortcut("tempo_down_5", "Shift+Down", "Tempo down 5 BPM"),
    Shortcut("tempo_reset", "Ctrl+0", "Original tempo"),
    Shortcut("loop_select", "Ctrl+L", "Select a loop"),
    Shortcut("loop_clear", "Ctrl+Shift+L", "Clear the loop"),
    Shortcut("metronome", "Ctrl+M", "Metronome on or off"),
    Shortcut("song_drums", "Ctrl+D", "Song drums on or off"),
    Shortcut("backing", "Ctrl+B", "Backing on or off"),
    Shortcut("mode_play", "Ctrl+1", "Play mode"),
    Shortcut("mode_wait", "Ctrl+2", "Wait mode"),
    Shortcut("mode_listen", "Ctrl+3", "Listen mode"),
    Shortcut("trainer", "Ctrl+T", "Speed trainer"),
    Shortcut("retry", "Ctrl+R", "Retry"),
    Shortcut("enter", "Return", "Full results or main action"),
    Shortcut("save_playing", "Ctrl+S", "Save my playing"),
    Shortcut("back", "Esc", "Back"),
    Shortcut("settings", "Ctrl+,", "Settings"),
    Shortcut("full_screen", "F11", "Full screen"),
    Shortcut("full_screen_2", "Ctrl+Shift+F", "Full screen"),
]
BINDABLE = frozenset(ascii_uppercase + digits + "`-=[]\\;',./")
RESERVED_KEYS = frozenset(shortcut.keys for shortcut in SHORTCUTS)


def default_keys():
    return {drum.key: drum.name for drum in DRUMS}


def is_reserved(key):
    return key not in BINDABLE


def drum_for(mapping, press):
    table = mapping.keys if press.source == "keyboard" else mapping.pitches
    return table.get(press.code)


def key_of(mapping, drum):
    return next((key for key, name in mapping.keys.items() if name == drum), None)


def pitches_of(mapping, drum):
    return sorted(pitch for pitch, name in mapping.pitches.items() if name == drum)


def bind_key(mapping, *, drum, key):
    assert not is_reserved(key)
    old_key = key_of(mapping, drum)
    other = mapping.keys.get(key)
    keys = {k: name for k, name in mapping.keys.items() if k != key and name != drum}
    keys[key] = drum
    if other and other != drum and old_key:
        keys[old_key] = other
    return replace(mapping, keys=keys)


def bind_pitch(mapping, *, drum, pitch):
    return replace(mapping, pitches=mapping.pitches | {pitch: drum})


def unbind_pitch(mapping, pitch):
    return replace(
        mapping, pitches={p: drum for p, drum in mapping.pitches.items() if p != pitch}
    )
