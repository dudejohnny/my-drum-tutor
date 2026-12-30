from collections import defaultdict
from dataclasses import make_dataclass
from io import BytesIO
from itertools import pairwise
from operator import attrgetter

import mido

from src.chart.drums import WRITE_PITCHES
from src.chart.model import TICKS
from src.chart.timing import tick_at

PlayedHit = make_dataclass("PlayedHit", ["at", "drum", "velocity"], frozen=True, slots=True)
Recording = make_dataclass(
    "Recording", ["title", "bpm", "played_hits"], frozen=True, slots=True
)
Timed = make_dataclass("Timed", ["tick", "order", "message"], frozen=True, slots=True)

NOTE_LENGTH = 60


def track_of(timed_messages):
    ordered = sorted(timed_messages, key=attrgetter("tick", "order"))
    start = Timed(0, 0, None)
    return mido.MidiTrack(
        after.message.copy(time=after.tick - before.tick)
        for before, after in pairwise([start, *ordered])
    )


def note_pair(*, tick, length, channel, pitch, velocity):
    yield Timed(
        tick, 3, mido.Message("note_on", channel=channel, note=pitch, velocity=velocity)
    )
    yield Timed(tick + length, 1, mido.Message("note_off", channel=channel, note=pitch))


def file_bytes(tracks):
    midi = mido.MidiFile(type=1, ticks_per_beat=TICKS, charset="utf-8")
    midi.tracks.extend(tracks)
    buffer = BytesIO()
    midi.save(file=buffer)
    return buffer.getvalue()


def heading(title, bpm):
    yield Timed(0, 0, mido.MetaMessage("track_name", name=title))
    yield Timed(0, 0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))


def conductor(source):
    yield from heading(source.title, source.bpm)
    meter = None
    for bar in source.bars:
        if (bar.numerator, bar.denominator) != meter:
            meter = bar.numerator, bar.denominator
            message = mido.MetaMessage(
                "time_signature", numerator=bar.numerator, denominator=bar.denominator
            )
            yield Timed(bar.start, 0, message)
    if [section.name for section in source.sections] != ["Song"]:
        for section in source.sections:
            marker = mido.MetaMessage("marker", text=section.name)
            yield Timed(source.bars[section.first_bar].start, 0, marker)


def drum_messages(source):
    yield Timed(0, 0, mido.MetaMessage("track_name", name="Drums"))
    for sticking in source.stickings:
        tick, pitch = sticking.note_id.split(":")
        text = f"sticking {pitch} {sticking.hand}"
        yield Timed(int(tick), 2, mido.MetaMessage("text", text=text))
    for note in source.raw_notes:
        yield from note_pair(
            tick=note.tick,
            length=NOTE_LENGTH,
            channel=9,
            pitch=note.pitch,
            velocity=note.velocity,
        )


def channel_messages(backing_notes):
    program = None
    for note in sorted(backing_notes, key=attrgetter("tick")):
        if note.program != program:
            program = note.program
            message = mido.Message("program_change", channel=note.channel, program=program)
            yield Timed(note.tick, 2, message)
        yield from note_pair(
            tick=note.tick,
            length=note.length,
            channel=note.channel,
            pitch=note.pitch,
            velocity=note.velocity,
        )


def write_song(source):
    channels = defaultdict(list)
    for note in source.backing_notes:
        channels[note.channel].append(note)
    tracks = [conductor(source), drum_messages(source)]
    tracks += [channel_messages(notes) for _, notes in sorted(channels.items())]
    return file_bytes([track_of(messages) for messages in tracks])


def played_messages(recording):
    yield from heading(recording.title, recording.bpm)
    for hit in recording.played_hits:
        yield from note_pair(
            tick=max(0, round(tick_at(hit.at, recording.bpm))),
            length=NOTE_LENGTH,
            channel=9,
            pitch=WRITE_PITCHES[hit.drum],
            velocity=100 if hit.velocity is None else hit.velocity,
        )


def write_hits(recording):
    return file_bytes([track_of(played_messages(recording))])
