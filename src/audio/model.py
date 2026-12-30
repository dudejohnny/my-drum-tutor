from dataclasses import make_dataclass

Pcm = make_dataclass("Pcm", ["samples", "rate"], frozen=True, slots=True)
Buses = make_dataclass(
    "Buses",
    [
        ("backing", float, 0.8),
        ("drums", float, 0.8),
        ("hits", float, 0.9),
        ("click", float, 0.7),
        ("count", float, 0.7),
    ],
    frozen=True,
    slots=True,
)
Shot = make_dataclass("Shot", ["frame", "pcm", "gain", "bus"], frozen=True, slots=True)
Cue = make_dataclass(
    "Cue", ["tick", "bus", "drum", "level", "accented"], frozen=True, slots=True
)
Timeline = make_dataclass(
    "Timeline",
    ["start", "lead", "length", "gap", "loops", "range_start"],
    frozen=True,
    slots=True,
)
Backing = make_dataclass("Backing", ["pcm", "origin"], frozen=True, slots=True)
Play = make_dataclass(
    "Play", ["timeline", "backing", "lead_shots", "shots"], frozen=True, slots=True
)
Halt = make_dataclass("Halt", [], frozen=True, slots=True)
Strike = make_dataclass("Strike", ["pcm", "gain"], frozen=True, slots=True)
SetBuses = make_dataclass("SetBuses", ["buses"], frozen=True, slots=True)
Shift = make_dataclass("Shift", ["origin"], frozen=True, slots=True)
Reading = make_dataclass("Reading", ["frame", "moment"], frozen=True, slots=True)
Segment = make_dataclass("Segment", ["frame", "run_frame", "rolling"], frozen=True, slots=True)
FillRequest = make_dataclass("FillRequest", ["frames", "moment"], frozen=True, slots=True)
OutputRequest = make_dataclass("OutputRequest", ["device", "rate"], frozen=True, slots=True)
OutputPort = make_dataclass("OutputPort", ["rate", "now", "close"], frozen=True, slots=True)
OutputDevice = make_dataclass(
    "OutputDevice", ["name", "index", "rate"], frozen=True, slots=True
)
DrumRequest = make_dataclass("DrumRequest", ["drum", "rate"], frozen=True, slots=True)
ClickRequest = make_dataclass("ClickRequest", ["accented", "rate"], frozen=True, slots=True)
BackingRequest = make_dataclass(
    "BackingRequest",
    ["song_id", "bpm", "song_bpm", "rate", "backing_notes", "audio_path", "length"],
    frozen=True,
    slots=True,
    kw_only=True,
)
