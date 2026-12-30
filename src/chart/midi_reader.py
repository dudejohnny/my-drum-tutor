from collections import Counter, defaultdict, deque
from dataclasses import make_dataclass, replace
from io import BytesIO
from itertools import accumulate, count, pairwise
from operator import attrgetter

import mido

from src.chart.model import (
    TICKS,
    BackingNote,
    Bar,
    Part,
    RawNote,
    Section,
    Source,
    Sticking,
)
from src.chart.timing import bar_at
from src.outcome import Outcome

DRUM_CHANNEL = 9
DRUM_WORDS = ["drum", "perc", "kit", "beat"]
MAX_BARS = 999

NOT_MIDI = "This is not a MIDI file."
FORMAT_2 = "MIDI format 2 is not supported. Save the file as format 0 or 1."
NO_NOTES = "This file has no notes."
NO_DRUMS = "This file has no drum notes. Choose the drum part yourself."
SMPTE = "This file uses SMPTE timing, which is not supported."
TOO_LONG = f"This file is longer than {MAX_BARS} bars."

Event = make_dataclass("Event", ["track", "tick", "message"], frozen=True, slots=True)
Tempo = make_dataclass("Tempo", ["bpm", "warnings"], frozen=True, slots=True)
Sounded = make_dataclass(
    "Sounded",
    ["track", "channel", "tick", "end", "pitch", "velocity", "program"],
    frozen=True,
    slots=True,
)
Signature = make_dataclass(
    "Signature", ["tick", "numerator", "denominator"], frozen=True, slots=True
)


def parse(data):
    try:
        midi = mido.MidiFile(file=BytesIO(data), clip=True)
        events = [
            Event(index, tick, message)
            for index, track in enumerate(midi.tracks)
            for tick, message in zip(
                accumulate(message.time for message in track), track, strict=True
            )
        ]
    except (
        OSError,
        EOFError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        mido.KeySignatureError,
    ):
        return Outcome(None, NOT_MIDI)
    if midi.type == 2:
        return Outcome(None, FORMAT_2)
    if midi.ticks_per_beat <= 0:
        return Outcome(None, SMPTE)
    events.sort(key=attrgetter("tick"))
    return Outcome((events, midi.ticks_per_beat))


def sounded_notes(events):
    programs = defaultdict(int)
    open_notes = defaultdict(deque)
    notes = []
    for event in events:
        message = event.message
        if message.type == "program_change":
            programs[message.channel] = message.program
        elif message.type in ("note_on", "note_off"):
            key = event.track, message.channel, message.note
            if message.type == "note_on" and message.velocity:
                open_notes[key].append(len(notes))
                notes.append(
                    Sounded(
                        event.track,
                        message.channel,
                        event.tick,
                        None,
                        message.note,
                        message.velocity,
                        programs[message.channel],
                    )
                )
            elif open_notes[key]:
                index = open_notes[key].popleft()
                notes[index] = replace(notes[index], end=event.tick)
    return close_notes(notes, events[-1].tick if events else 0)


def close_notes(notes, song_end):
    next_tick = {}
    closed = []
    for note in reversed(notes):
        key = note.track, note.channel, note.pitch
        if note.end is None:
            note = replace(note, end=max(note.tick + 1, next_tick.get(key, song_end)))
        next_tick[key] = note.tick
        closed.append(note)
    return closed[::-1]


def find_parts(events, notes):
    names = {e.track: e.message.name for e in events if e.message.type == "track_name"}
    counts = Counter((note.track, note.channel) for note in notes)
    return [
        Part(track, channel, names.get(track, ""), n)
        for (track, channel), n in sorted(counts.items())
    ]


def detect(parts):
    on_drum_channel = [part for part in parts if part.channel == DRUM_CHANNEL]
    named = [p for p in parts if any(word in p.name.casefold() for word in DRUM_WORDS)]
    return max(on_drum_channel or named, key=attrgetter("note_count"), default=None)


def rescale(tick, ticks_per_beat):
    return round(tick * TICKS / ticks_per_beat)


def signatures(events, ticks_per_beat):
    found = [
        Signature(rescale(e.tick, ticks_per_beat), e.message.numerator, e.message.denominator)
        for e in events
        if e.message.type == "time_signature"
    ]
    return [Signature(0, 4, 4), *found]


def make_bars(signature_list, end):
    tick = 0
    pending = deque(signature_list)
    current = pending.popleft()
    for index in count():
        while pending and pending[0].tick <= tick:
            current = pending.popleft()
        length = TICKS * 4 * current.numerator // current.denominator
        yield Bar(index, tick, length, current.numerator, current.denominator)
        tick += length
        if tick >= end:
            return


def make_sections(events, bars, ticks_per_beat):
    starts = {}
    end = bars[-1].start + bars[-1].length
    for event in events:
        if event.message.type == "marker":
            tick = rescale(event.tick, ticks_per_beat)
            if tick < end:
                starts[bar_at(bars, tick).index] = event.message.text.strip() or "Section"
    if not starts:
        return [Section("Song", 0, len(bars) - 1)]
    starts.setdefault(0, "Start")
    marks = [*sorted(starts.items()), (len(bars), "")]
    return [Section(name, first, after - 1) for (first, name), (after, _) in pairwise(marks)]


def tempo_of(events, ticks_per_beat, bars):
    tempos = [e for e in events if e.message.type == "set_tempo"]
    if not tempos:
        return Tempo(120.0, [])
    bpm = round(mido.tempo2bpm(tempos[0].message.tempo), 2)
    for event in tempos[1:]:
        if event.message.tempo != tempos[0].message.tempo:
            number = bar_at(bars, rescale(event.tick, ticks_per_beat)).index + 1
            warning = f"The tempo changes at bar {number}. This song may not play correctly."
            return Tempo(bpm, [warning])
    return Tempo(bpm, [])


def drum_notes(chosen, ticks_per_beat):
    kept = {}
    for note in chosen:
        key = note.tick, note.pitch
        if key not in kept or kept[key].velocity < note.velocity:
            kept[key] = note
    return [
        RawNote(f"{tick}:{pitch}", rescale(tick, ticks_per_beat), pitch, note.velocity)
        for (tick, pitch), note in sorted(kept.items())
    ]


def stickings_in(events, track):
    for event in events:
        if event.track == track and event.message.type == "text":
            match event.message.text.split():
                case ["sticking", pitch, ("R" | "L") as hand] if pitch.isdigit():
                    yield Sticking(f"{event.tick}:{pitch}", hand)


def title_of(events):
    return next(
        (
            e.message.name.strip()
            for e in events
            if e.message.type == "track_name" and e.track == 0
        ),
        "",
    )


def read_midi(read_request):
    parsed = parse(read_request.data)
    if parsed.problem:
        return parsed
    events, ticks_per_beat = parsed.value
    notes = sounded_notes(events)
    if not notes:
        return Outcome(None, NO_NOTES)
    parts = find_parts(events, notes)
    wanted = read_request.part
    if wanted:
        part = next(
            (p for p in parts if (p.track, p.channel) == (wanted.track, wanted.channel)), None
        )
    else:
        part = detect(parts)
    chosen = [n for n in notes if part and (n.track, n.channel) == (part.track, part.channel)]
    end = max(rescale(note.end, ticks_per_beat) for note in notes)
    end = max(end, max(rescale(note.tick, ticks_per_beat) for note in notes) + 1)
    bars = []
    for bar in make_bars(signatures(events, ticks_per_beat), end):
        if bar.index >= MAX_BARS:
            return Outcome(None, TOO_LONG)
        bars.append(bar)
    tempo = tempo_of(events, ticks_per_beat, bars)
    backing = [
        BackingNote(
            rescale(n.tick, ticks_per_beat),
            max(1, rescale(n.end, ticks_per_beat) - rescale(n.tick, ticks_per_beat)),
            n.pitch,
            n.velocity,
            n.program,
            n.channel,
        )
        for n in notes
        if part
        and n.channel != DRUM_CHANNEL
        and (n.track, n.channel)
        != (
            part.track,
            part.channel,
        )
    ]
    source = Source(
        title=title_of(events),
        bpm=tempo.bpm,
        bars=bars,
        raw_notes=drum_notes(chosen, ticks_per_beat),
        backing_notes=backing,
        sections=make_sections(events, bars, ticks_per_beat),
        parts=parts,
        part=part,
        stickings=list(stickings_in(events, part.track)) if part else [],
        warnings=tempo.warnings,
    )
    return Outcome(source, None if part else NO_DRUMS)
