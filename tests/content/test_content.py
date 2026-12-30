from collections import Counter
from operator import attrgetter

import pytest

from src.chart.checks import checks
from src.chart.derive import derive
from src.chart.drums import FEET
from src.chart.midi_reader import read_midi
from src.chart.model import ReadRequest
from src.content.beats import BEATS
from src.content.build import PIECES, build, chord_of, source_of
from src.content.rudiments import RUDIMENTS
from src.content.songs import SONGS


def chart_of(piece):
    new_song = build(piece)
    source = read_midi(ReadRequest(new_song.data)).value
    return new_song, source, derive(source, new_song.details.recipe)


def test_the_starter_set_is_the_agreed_size_with_unique_ids():
    assert (len(BEATS), len(RUDIMENTS), len(SONGS)) == (20, 12, 3)
    assert len({piece.id for piece in PIECES}) == len(PIECES)
    assert all(piece.id.isalnum() for piece in PIECES)
    assert {piece.difficulty for piece in PIECES} == {1, 2, 3, 4}


@pytest.mark.parametrize("piece", PIECES, ids=lambda piece: piece.id)
def test_every_piece_reads_back_as_written_and_is_playable(piece):
    written = source_of(piece)
    new_song, source, chart = chart_of(piece)
    assert source.bars == written.bars and source.raw_notes == written.raw_notes
    assert source.sections == written.sections
    order = attrgetter("tick", "channel", "pitch")
    assert sorted(source.backing_notes, key=order) == sorted(written.backing_notes, key=order)
    assert checks(source, chart) == [] and chart.notes
    assert new_song.details.bar_count == len(written.bars)


@pytest.mark.parametrize("piece", SONGS, ids=lambda piece: piece.id)
def test_songs_are_full_length_with_sections(piece):
    _, _, chart = chart_of(piece)
    assert 40 <= len(chart.bars) <= 72 and len(chart.sections) >= 5


def test_every_rudiment_hand_note_has_a_sticking_mark():
    for piece in RUDIMENTS:
        _, _, chart = chart_of(piece)
        missing = [n for n in chart.notes if n.drum not in FEET and not n.sticking]
        assert missing == [], piece.title


def test_fills_and_double_bass_carry_stickings():
    for piece in BEATS:
        _, _, chart = chart_of(piece)
        assert any(note.sticking for note in chart.notes), piece.title
    _, _, chart = chart_of(next(p for p in BEATS if p.title == "Double Trouble"))
    kicks = [n for n in chart.notes if n.drum == "kick"]
    assert all(n.sticking in ("R", "L") for n in kicks)


def test_every_notation_feature_ships():
    ornaments, meters, levels = Counter(), set(), set()
    for piece in PIECES:
        _, _, chart = chart_of(piece)
        ornaments.update(note.ornament for note in chart.notes)
        meters.update((bar.numerator, bar.denominator) for bar in chart.bars)
        levels.update(note.level for note in chart.notes)
    assert all(ornaments[name] for name in ["flam", "drag", "roll"])
    assert {(4, 4), (3, 4), (6, 8)} <= meters
    assert levels == {"ghost", "normal", "accent"}


def test_chords():
    assert (chord_of("Bb").root, chord_of("Am").tones) == (10, [0, 3, 7])
    assert chord_of("Em7").tones == [0, 3, 7, 10]
