from dataclasses import make_dataclass, replace
from itertools import accumulate, cycle

from src.chart.derive import default_recipe, derive
from src.chart.midi_reader import read_midi
from src.chart.midi_writer import write_song
from src.chart.model import TICKS, BackingNote, ReadRequest, Section, Source
from src.content.beats import BEATS
from src.content.patterns import parse
from src.content.rudiments import RUDIMENTS
from src.content.songs import SONGS
from src.store.model import NewSong, SongDetails
from src.store.songs import describe

PIECES = [*BEATS, *RUDIMENTS, *SONGS]
CONTENT_VERSION = 1

Chord = make_dataclass("Chord", ["root", "tones"], frozen=True, slots=True)
Voice = make_dataclass(
    "Voice",
    ["channel", "program", "velocity", "octave", "steps", "tones", "length"],
    frozen=True,
    slots=True,
)

ROOTS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
BASS = Voice(0, 33, 90, 36, (0, 1, 2, 3), "root", 0.9)
BASS_EIGHTHS = Voice(0, 33, 84, 36, (0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5), "root", 0.45)
KEYS = Voice(1, 4, 55, 60, (0,), "chord", 3.8)
STABS = Voice(1, 4, 55, 60, (0.5, 1.5, 2.5, 3.5), "chord", 0.3)
GUITAR = Voice(2, 29, 50, 48, (0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5), "fifth", 0.4)
STYLES = {"rock": [BASS, KEYS], "band": [BASS_EIGHTHS, STABS, GUITAR], "": []}


def chord_of(name):
    root = ROOTS[name[0]]
    rest = name[1:]
    if rest[:1] in ("#", "b"):
        root += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    third = 3 if rest.startswith("m") else 4
    seventh = [10] if rest.endswith("7") else []
    return Chord(root % 12, [0, third, 7, *seventh])


def voice_pitches(voice, chord):
    intervals = {"root": [0], "fifth": [0, 7], "chord": chord.tones}[voice.tones]
    return [voice.octave + chord.root + interval for interval in intervals]


def voice_notes(voice, chord, bar):
    beats = bar.length / TICKS
    for step in voice.steps:
        if step >= beats:
            continue
        tick = bar.start + round(step * TICKS)
        length = round(min(voice.length, beats - step) * TICKS)
        for pitch in voice_pitches(voice, chord):
            yield BackingNote(tick, length, pitch, voice.velocity, voice.program, voice.channel)


def backing_notes(piece, bars):
    if not piece.style:
        return []
    chords = cycle(chord_of(name) for name in piece.chords.split())
    return [
        note
        for bar, chord in zip(bars, chords, strict=False)
        for voice in STYLES[piece.style]
        for note in voice_notes(voice, chord, bar)
    ]


def sections_of(piece):
    names = [name for name, _ in piece.sections]
    ends = list(accumulate(count for _, count in piece.sections))
    starts = [0, *ends[:-1]]
    return [
        Section(name, first, end - 1)
        for name, first, end in zip(names, starts, ends, strict=True)
    ]


def source_of(piece):
    pattern = parse(piece)
    assert sum(count for _, count in piece.sections) == len(pattern.bars)
    return Source(
        title=piece.title,
        bpm=float(piece.bpm),
        bars=pattern.bars,
        raw_notes=pattern.raw_notes,
        backing_notes=backing_notes(piece, pattern.bars),
        sections=sections_of(piece),
        parts=[],
        part=None,
        stickings=pattern.stickings,
        warnings=[],
    )


def recipe_for(source, pattern_drums):
    recipe = default_recipe(source)
    if "snare_rim" in pattern_drums:
        return replace(recipe, mapping={40: "snare_rim"})
    return recipe


def build(piece):
    source = source_of(piece)
    data = write_song(source)
    read = read_midi(ReadRequest(data)).value
    drums = {"snare_rim" for raw in read.raw_notes if raw.pitch == 40}
    recipe = recipe_for(read, drums)
    details = SongDetails(
        id=piece.id,
        title=piece.title,
        artist=piece.artist,
        difficulty=piece.difficulty,
        tags=piece.tags,
        built_in=True,
        backing_kind="midi" if source.backing_notes else "none",
        recipe=recipe,
    )
    return NewSong(describe(details, read, derive(read, recipe)), data, None)
