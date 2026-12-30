from dataclasses import make_dataclass

Press = make_dataclass(
    "Press", ["source", "code", "velocity", "moment"], frozen=True, slots=True
)
Stroke = make_dataclass(
    "Stroke", ["source", "drum", "velocity", "moment"], frozen=True, slots=True
)
InputRequest = make_dataclass("InputRequest", ["device", "now"], frozen=True, slots=True)
InputStatus = make_dataclass(
    "InputStatus", ["name", "connected", "last_moment"], frozen=True, slots=True
)
InputPort = make_dataclass("InputPort", ["status", "poll", "close"], frozen=True, slots=True)
