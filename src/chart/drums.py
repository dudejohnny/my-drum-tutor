from dataclasses import make_dataclass

Drum = make_dataclass("Drum", ["name", "label", "step", "head", "key"], frozen=True, slots=True)

DRUMS = [
    Drum("kick", "Kick", 1, "round", "B"),
    Drum("snare", "Snare", 5, "round", "F"),
    Drum("snare_rim", "Rim shot", 5, "slashed", "G"),
    Drum("cross_stick", "Cross-stick", 5, "cross", "V"),
    Drum("hihat_closed", "Hi-hat", 9, "cross", "J"),
    Drum("hihat_open", "Open hi-hat", 9, "circled", "K"),
    Drum("hihat_pedal", "Hi-hat pedal", -1, "cross", "N"),
    Drum("tom_1", "Tom 1", 7, "round", "D"),
    Drum("tom_2", "Tom 2", 6, "round", "S"),
    Drum("floor_tom", "Floor tom", 3, "round", "A"),
    Drum("crash", "Crash", 10, "cross", "L"),
    Drum("ride", "Ride", 8, "cross", "H"),
    Drum("ride_bell", "Ride bell", 8, "diamond", ";"),
]
DRUM_BY_NAME = {drum.name: drum for drum in DRUMS}
FEET = {"kick", "hihat_pedal"}

PITCHES_BY_DRUM = {
    "kick": [36, 35],
    "snare": [38, 40],
    "cross_stick": [37],
    "hihat_closed": [42],
    "hihat_open": [46],
    "hihat_pedal": [44],
    "tom_1": [48, 50],
    "tom_2": [45, 47],
    "floor_tom": [43, 41],
    "crash": [49],
    "ride": [51, 59],
    "ride_bell": [53],
}
CHART_PITCHES = {pitch: drum for drum, pitches in PITCHES_BY_DRUM.items() for pitch in pitches}
WRITE_PITCHES = {drum: pitches[0] for drum, pitches in PITCHES_BY_DRUM.items()} | {
    "snare_rim": 40
}
NEAREST = {57: "crash", 52: "crash", 55: "crash"}

PITCH_NAMES = dict(
    enumerate(
        [
            "Acoustic bass drum",
            "Bass drum 1",
            "Side stick",
            "Acoustic snare",
            "Hand clap",
            "Electric snare",
            "Low floor tom",
            "Closed hi-hat",
            "High floor tom",
            "Pedal hi-hat",
            "Low tom",
            "Open hi-hat",
            "Low-mid tom",
            "Hi-mid tom",
            "Crash cymbal 1",
            "High tom",
            "Ride cymbal 1",
            "Chinese cymbal",
            "Ride bell",
            "Tambourine",
            "Splash cymbal",
            "Cowbell",
            "Crash cymbal 2",
            "Vibraslap",
            "Ride cymbal 2",
            "High bongo",
            "Low bongo",
            "Mute high conga",
            "Open high conga",
            "Low conga",
            "High timbale",
            "Low timbale",
            "High agogo",
            "Low agogo",
            "Cabasa",
            "Maracas",
            "Short whistle",
            "Long whistle",
            "Short guiro",
            "Long guiro",
            "Claves",
            "High wood block",
            "Low wood block",
            "Mute cuica",
            "Open cuica",
            "Mute triangle",
            "Open triangle",
        ],
        start=35,
    )
)


def pitch_name(pitch):
    return PITCH_NAMES.get(pitch, f"Note {pitch}")
