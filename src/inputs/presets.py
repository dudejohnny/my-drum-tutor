from dataclasses import make_dataclass

from src.chart.drums import CHART_PITCHES

Preset = make_dataclass("Preset", ["name", "pitches", "built_in"], frozen=True, slots=True)


def pitch_map(**drum_pitches):
    return {pitch: drum for drum, pitches in drum_pitches.items() for pitch in pitches}


GENERAL_MIDI = Preset("General MIDI", CHART_PITCHES | {57: "crash", 55: "crash"}, True)
ROLAND = Preset(
    "Roland",
    pitch_map(
        kick=[36],
        snare=[38],
        snare_rim=[40],
        cross_stick=[37],
        hihat_closed=[42, 22],
        hihat_open=[46, 26],
        hihat_pedal=[44],
        tom_1=[48, 50],
        tom_2=[45, 47],
        floor_tom=[43, 58],
        crash=[49, 55, 57, 52],
        ride=[51, 59],
        ride_bell=[53],
    ),
    True,
)
YAMAHA = Preset(
    "Yamaha",
    pitch_map(
        kick=[36],
        snare=[38],
        snare_rim=[40],
        cross_stick=[37],
        hihat_closed=[42],
        hihat_open=[46],
        hihat_pedal=[44],
        tom_1=[48, 50],
        tom_2=[47, 45],
        floor_tom=[43, 41],
        crash=[49, 55, 57, 52],
        ride=[51, 59],
        ride_bell=[53],
    ),
    True,
)
ALESIS = Preset(
    "Alesis",
    pitch_map(
        kick=[36],
        snare=[38],
        snare_rim=[40],
        cross_stick=[37],
        hihat_closed=[42],
        hihat_open=[46, 23],
        hihat_pedal=[44, 21],
        tom_1=[48, 50],
        tom_2=[45, 47],
        floor_tom=[43, 41],
        crash=[49, 57, 55],
        ride=[51, 59],
        ride_bell=[53],
    ),
    True,
)
BUILT_IN = [GENERAL_MIDI, ROLAND, YAMAHA, ALESIS]
VENDORS = {
    "roland": ROLAND,
    "td-": ROLAND,
    "yamaha": YAMAHA,
    "dtx": YAMAHA,
    "alesis": ALESIS,
    "nitro": ALESIS,
}


def preset_for(device_name):
    lowered = device_name.casefold()
    return next((preset for word, preset in VENDORS.items() if word in lowered), GENERAL_MIDI)
