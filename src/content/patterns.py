from collections import defaultdict
from dataclasses import make_dataclass

from src.chart.drums import FEET, WRITE_PITCHES
from src.chart.model import TICKS, Bar, RawNote, Sticking

Piece = make_dataclass(
    "Piece",
    [
        "id",
        "title",
        "artist",
        "difficulty",
        "tags",
        "bpm",
        "meter",
        "blocks",
        "arrangement",
        "sections",
        ("chords", str, ""),
        ("style", str, ""),
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
Mark = make_dataclass("Mark", ["sign", "accented"], frozen=True, slots=True)
BlockLine = make_dataclass("BlockLine", ["code", "text"], frozen=True, slots=True)
HandMark = make_dataclass("HandMark", ["tick", "hand"], frozen=True, slots=True)
Cell = make_dataclass(
    "Cell", ["drum", "tick", "length", "mark", "accented"], frozen=True, slots=True
)
Pattern = make_dataclass("Pattern", ["bars", "raw_notes", "stickings"], frozen=True, slots=True)
Stroke = make_dataclass("Stroke", ["tick", "drum", "velocity", "hand"], frozen=True, slots=True)

CODES = {
    "Cr": "crash",
    "Rd": "ride",
    "Bl": "ride_bell",
    "Hh": "hihat_closed",
    "Ho": "hihat_open",
    "T1": "tom_1",
    "T2": "tom_2",
    "Sn": "snare",
    "Rm": "snare_rim",
    "Xs": "cross_stick",
    "Ft": "floor_tom",
    "Bd": "kick",
    "Hf": "hihat_pedal",
}
NORMAL, ACCENT, GHOST, GRACE, ROLL = 80, 115, 30, 45, 72
GRACE_TICKS = 30
ROLL_TICKS = 48
ROLL_END = 120
HANDS = "St"
GRACES = {"f": 1, "d": 2}


def cells_of(text):
    accented = False
    for mark in text.replace(" ", ""):
        if mark == ">":
            accented = True
        else:
            yield Mark(mark, accented)
            accented = False


def block_lines(block):
    for line in block.strip().splitlines():
        code, _, text = line.strip().partition(" ")
        yield BlockLine(code, text)


def block_cells(block, bar):
    for block_line in block_lines(block):
        if block_line.code == HANDS:
            continue
        marks = list(cells_of(block_line.text))
        length = bar.length // len(marks)
        for i, mark in enumerate(marks):
            if mark.sign != "-":
                yield Cell(
                    CODES[block_line.code],
                    bar.start + i * length,
                    length,
                    mark.sign,
                    mark.accented,
                )


def hand_marks(block, bar):
    for block_line in block_lines(block):
        if block_line.code == HANDS:
            marks = list(cells_of(block_line.text))
            length = bar.length // len(marks)
            for i, mark in enumerate(marks):
                if mark.sign != "-":
                    yield HandMark(bar.start + i * length, mark.sign)


def velocity_of(cell):
    if cell.accented or cell.mark in "XO":
        return ACCENT
    return GHOST if cell.mark in "grl" else NORMAL


def cell_strokes(cell):
    hand = cell.mark.upper() if cell.mark in "RLrl" else None
    for i in range(GRACES.get(cell.mark, 0), 0, -1):
        tick = cell.tick - i * GRACE_TICKS
        assert tick >= 0
        yield Stroke(tick, cell.drum, GRACE, None)
    yield Stroke(cell.tick, cell.drum, velocity_of(cell), hand)


def roll_strokes(cells):
    assert len(cells) > 1
    end = cells[-1].tick + cells[-1].length - ROLL_END
    for tick in range(cells[0].tick, end + 1, ROLL_TICKS):
        yield Stroke(tick, cells[0].drum, ROLL, None)


def drum_strokes(cells):
    ordered = sorted(cells, key=lambda cell: cell.tick)
    run = []
    for cell in ordered:
        if cell.mark == "z" and (not run or run[-1].tick + run[-1].length == cell.tick):
            run.append(cell)
            continue
        if run:
            yield from roll_strokes(run)
            run = []
        if cell.mark == "z":
            run.append(cell)
        else:
            yield from cell_strokes(cell)
    if run:
        yield from roll_strokes(run)


def make_bars(piece):
    numerator, denominator = piece.meter
    length = TICKS * 4 * numerator // denominator
    return [
        Bar(i, i * length, length, numerator, denominator)
        for i in range(len(piece.arrangement.replace(" ", "")))
    ]


def parse(piece):
    bars = make_bars(piece)
    cells = defaultdict(list)
    hands = {}
    for bar, letter in zip(bars, piece.arrangement.replace(" ", ""), strict=True):
        found = hand_marks(piece.blocks[letter], bar)
        hands |= {hand_mark.tick: hand_mark.hand for hand_mark in found}
        for cell in block_cells(piece.blocks[letter], bar):
            cells[cell.drum].append(cell)
    strokes = sorted(
        (stroke for found in cells.values() for stroke in drum_strokes(found)),
        key=lambda stroke: (stroke.tick, WRITE_PITCHES[stroke.drum]),
    )
    notes = [
        RawNote(f"{s.tick}:{WRITE_PITCHES[s.drum]}", s.tick, WRITE_PITCHES[s.drum], s.velocity)
        for s in strokes
    ]
    stickings = [
        Sticking(f"{s.tick}:{WRITE_PITCHES[s.drum]}", hand)
        for s in strokes
        if (
            hand := s.hand or (s.drum not in FEET and s.velocity != GRACE and hands.get(s.tick))
        )
    ]
    assert len({note.id for note in notes}) == len(notes)
    return Pattern(bars, notes, stickings)
