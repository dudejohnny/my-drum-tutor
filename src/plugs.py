from dataclasses import make_dataclass

from src.audio import (
    backing_audio,
    backing_midi,
    backing_none,
    click_beep,
    click_wood,
    kit_acoustic,
    kit_electronic,
)
from src.notation import full, heads

Plugs = make_dataclass(
    "Plugs",
    ["notations", "kits", "clicks", "backings"],
    frozen=True,
    slots=True,
)

PLUGS = Plugs(
    notations={"full": full.line_shapes, "heads": heads.line_shapes},
    kits={"acoustic": kit_acoustic.drum_pcm, "electronic": kit_electronic.drum_pcm},
    clicks={"wood": click_wood.click_pcm, "beep": click_beep.click_pcm},
    backings={
        "midi": backing_midi.render,
        "audio": backing_audio.render,
        "none": backing_none.render,
    },
)
