from dataclasses import make_dataclass

Outcome = make_dataclass("Outcome", ["value", ("problem", str, None)], frozen=True, slots=True)
