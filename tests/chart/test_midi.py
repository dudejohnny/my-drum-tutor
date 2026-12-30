from io import BytesIO

import mido
import pytest

from src.chart import midi_reader, midi_writer
from src.chart.model import (
    BackingNote,
    Bar,
    RawNote,
    ReadRequest,
    Section,
    Source,
    Sticking,
)
from src.chart.timing import bar_at, beam_groups, beats, seconds_at, tick_at


def midi_bytes(*tracks, type=1, ticks=480):
    midi = mido.MidiFile(type=type, ticks_per_beat=ticks)
    for messages in tracks:
        midi.tracks.append(mido.MidiTrack(messages))
    buffer = BytesIO()
    midi.save(file=buffer)
    return buffer.getvalue()


def note(pitch, *, channel=9, after=0, length=60, velocity=90):
    return [
        mido.Message("note_on", note=pitch, channel=channel, velocity=velocity, time=after),
        mido.Message("note_off", note=pitch, channel=channel, time=length),
    ]


def read(data, part=None):
    return midi_reader.read_midi(ReadRequest(data, part))


@pytest.mark.parametrize("type", [0, 1])
def test_reads_both_formats_and_rescales_384_to_960(type):
    outcome = read(midi_bytes(note(36, after=384), type=type, ticks=384))
    assert outcome.problem is None
    assert outcome.value.raw_notes == [RawNote("384:36", 960, 36, 90)]
    assert outcome.value.bpm == 120


def test_detects_channel_ten_and_keeps_other_parts_as_backing():
    bass = [mido.Message("program_change", channel=1, program=33), *note(40, channel=1)]
    source = read(midi_bytes(bass, note(36) + note(38))).value
    assert (source.part.track, source.part.channel) == (1, 9)
    assert [(n.pitch, n.program, n.channel) for n in source.backing_notes] == [(40, 33, 1)]
    assert [n.pitch for n in source.raw_notes] == [36, 38]


def test_detects_a_track_named_like_drums():
    named = [mido.MetaMessage("track_name", name="My Kit"), *note(36, channel=0)]
    source = read(midi_bytes(note(60, channel=2), named)).value
    assert (source.part.track, source.part.channel) == (1, 0)


def test_no_drums_offers_the_parts_and_a_chosen_part_is_used():
    data = midi_bytes(note(60, channel=0), note(36, channel=2))
    outcome = read(data)
    assert outcome.problem == midi_reader.NO_DRUMS
    assert outcome.value.part is None and outcome.value.raw_notes == []
    chosen = read(data, outcome.value.parts[1]).value
    assert [n.pitch for n in chosen.raw_notes] == [36]
    assert [n.pitch for n in chosen.backing_notes] == [60]


def test_duplicates_keep_the_louder_note():
    both = [
        mido.Message("note_on", note=36, channel=9, velocity=50),
        mido.Message("note_on", note=36, channel=9, velocity=120),
        mido.Message("note_off", note=36, channel=9, time=60),
    ]
    assert [n.velocity for n in read(midi_bytes(both)).value.raw_notes] == [120]


def test_bars_follow_changing_time_signatures():
    conductor = [
        mido.MetaMessage("time_signature", numerator=4, denominator=4),
        mido.MetaMessage("time_signature", numerator=7, denominator=8, time=1920),
    ]
    source = read(midi_bytes(conductor, note(36, after=1920 + 1680))).value
    assert [(b.start, b.length, b.numerator) for b in source.bars] == [
        (0, 3840, 4),
        (3840, 3360, 7),
        (7200, 3360, 7),
    ]


def test_tempo_change_warns_with_the_bar_number():
    conductor = [
        mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(100)),
        mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(130), time=1920 * 2),
    ]
    source = read(midi_bytes(conductor, note(36, after=1920 * 3))).value
    assert source.bpm == 100
    assert source.warnings == ["The tempo changes at bar 3. This song may not play correctly."]


def test_markers_become_sections():
    conductor = [
        mido.MetaMessage("marker", text="Verse", time=1920),
        mido.MetaMessage("marker", text="Chorus", time=1920 * 2),
    ]
    source = read(midi_bytes(conductor, note(36, after=1920 * 4))).value
    assert source.sections == [
        Section("Start", 0, 0),
        Section("Verse", 1, 2),
        Section("Chorus", 3, 4),
    ]


@pytest.mark.parametrize(
    ("data", "problem"),
    [
        (b"not midi at all", midi_reader.NOT_MIDI),
        (midi_bytes(note(36), type=2), midi_reader.FORMAT_2),
        (midi_bytes([mido.MetaMessage("track_name", name="x")]), midi_reader.NO_NOTES),
        (midi_bytes(note(60, channel=0)), midi_reader.NO_DRUMS),
        (midi_bytes(note(36, after=1920 * 1001)), midi_reader.TOO_LONG),
    ],
)
def test_problems_are_plain_sentences(data, problem):
    assert read(data).problem == problem


def sample_source():
    bars = [Bar(0, 0, 3840, 4, 4), Bar(1, 3840, 2880, 6, 8)]
    return Source(
        title="Round trip",
        bpm=96.0,
        bars=bars,
        raw_notes=[RawNote("0:36", 0, 36, 100), RawNote("3840:38", 3840, 38, 30)],
        backing_notes=[BackingNote(0, 960, 40, 80, 33, 1)],
        sections=[Section("A", 0, 0), Section("B", 1, 1)],
        parts=[],
        part=None,
        stickings=[Sticking("3840:38", "L")],
        warnings=[],
    )


def test_a_written_song_reads_back_the_same():
    source = sample_source()
    back = read(midi_writer.write_song(source)).value
    for name in ["title", "bpm", "bars", "raw_notes", "backing_notes", "sections"]:
        assert getattr(back, name) == getattr(source, name), name
    assert back.stickings == source.stickings


def test_recorded_hits_become_drum_notes_at_their_times():
    hits = [
        midi_writer.PlayedHit(0.5, "snare_rim", 70),
        midi_writer.PlayedHit(1.0, "kick", None),
    ]
    data = midi_writer.write_hits(midi_writer.Recording("Take", 120.0, hits))
    source = read(data).value
    assert [(n.tick, n.pitch, n.velocity) for n in source.raw_notes] == [
        (960, 40, 70),
        (1920, 36, 100),
    ]


def test_timing_functions():
    assert seconds_at(1920, 120) == 1.0
    assert tick_at(1.0, 120) == 1920
    bars = sample_source().bars
    assert bar_at(bars, 3839).index == 0 and bar_at(bars, 3840).index == 1
    assert beats(bars[1]) == [3840, 5280]
    assert beam_groups(Bar(0, 0, 3360, 7, 8)) == [0, 960, 1920]
    assert beam_groups(Bar(0, 0, 2400, 5, 8)) == [0, 1440]
    assert beats(Bar(0, 0, 2400, 5, 8)) == [0, 480, 960, 1440, 1920]
    assert beam_groups(Bar(0, 0, 3840, 2, 2)) == [0, 960, 1920, 2880]
