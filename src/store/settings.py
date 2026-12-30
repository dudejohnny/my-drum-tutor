import json
from dataclasses import astuple, replace

from src.audio.model import Buses
from src.chart.model import Thresholds
from src.inputs.presets import Preset
from src.store.codec import decode, encode
from src.store.model import (
    AudioSettings,
    CalibrationKey,
    InputSettings,
    Seeded,
    WindowPlace,
)


def read_doc(database, name):
    row = database.execute("SELECT doc FROM settings WHERE name = ?", (name,)).fetchone()
    return json.loads(row["doc"]) if row else {}


def write_doc(database, name, doc):
    with database:
        database.execute(
            "INSERT INTO settings(name, doc) VALUES(?, ?) "
            "ON CONFLICT(name) DO UPDATE SET doc = excluded.doc",
            (name, json.dumps(doc)),
        )


def preset_from(doc):
    pitches = {int(pitch): drum for pitch, drum in doc["pitches"].items()}
    return Preset(doc["name"], pitches, False)


def load_input(database):
    settings = decode(InputSettings, read_doc(database, "input"))
    return replace(settings, presets=[preset_from(p) for p in settings.presets])


def save_input(database, input_settings):
    write_doc(database, "input", encode(input_settings))


def load_audio(database):
    settings = decode(AudioSettings, read_doc(database, "audio"))
    if isinstance(settings.buses, dict):
        settings = replace(settings, buses=decode(Buses, settings.buses))
    return settings


def save_audio(database, audio_settings):
    write_doc(database, "audio", encode(audio_settings))


def load_calibrations(database):
    return {
        CalibrationKey(*key.split("|", 2)): seconds
        for key, seconds in read_doc(database, "calibration").items()
    }


def save_calibrations(database, calibrations):
    doc = {"|".join(astuple(key)): seconds for key, seconds in calibrations.items()}
    write_doc(database, "calibration", doc)


def load_kit_ranges(database):
    return {
        device: decode(Thresholds, doc)
        for device, doc in read_doc(database, "kit_ranges").items()
    }


def save_kit_ranges(database, kit_ranges):
    doc = {device: encode(found) for device, found in kit_ranges.items()}
    write_doc(database, "kit_ranges", doc)


def load_window(database):
    return decode(WindowPlace, read_doc(database, "window"))


def save_window(database, window_place):
    write_doc(database, "window", encode(window_place))


def load_seeded(database):
    return decode(Seeded, read_doc(database, "seeded"))


def save_seeded(database, seeded):
    write_doc(database, "seeded", encode(seeded))
