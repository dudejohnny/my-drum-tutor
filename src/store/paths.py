import json
import os
import sys
from dataclasses import make_dataclass
from pathlib import Path

from src.store.codec import FileWrite, write_atomic

APP_NAME = "My Drum Tutor"
HOME_VARIABLE = "MY_DRUM_TUTOR_HOME"

Places = make_dataclass("Places", ["library", "pointer"], frozen=True, slots=True)


def application_data():
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"], APP_NAME)
    return Path.home() / "Library" / "Application Support" / APP_NAME


def places_from_environment():
    home = os.environ.get(HOME_VARIABLE)
    if home:
        pointer = Path(home, "location.json")
        fallback = Path(home, "library")
    else:
        pointer = application_data() / "location.json"
        fallback = Path.home() / APP_NAME
    try:
        library = Path(json.loads(pointer.read_text("utf-8"))["library"])
    except (OSError, ValueError, KeyError, TypeError):
        library = fallback
    return Places(library, pointer)


def point_to(places):
    places.pointer.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"library": str(places.library)})
    write_atomic(FileWrite(places.pointer, text.encode()))
