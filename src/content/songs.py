from src.content.patterns import Piece

INTRO = """
Hh x-x- x-x- x-x- x-x-
Bd o--- ---- o--- ----
"""
VERSE = """
Hh x-x- x-x- x-x- x-x-
Sn ---- x--- ---- x---
Bd o--- ---- o-o- ----
"""
VERSE_PUSH = """
Hh x-x- x-x- x-x- x-x-
Sn ---- x--g ---- x---
Bd o--- --o- o-o- ----
"""
CHORUS = """
Cr X--- ---- ---- ----
Rd --x- x-x- x-x- x-x-
Sn ---- X--- ---- X---
Bd o--- o-o- o--- o-o-
"""
CHORUS_RIDE = """
Rd x-x- x-x- x-x- x-x-
Sn ---- X--- ---- X---
Bd o--- o-o- o--- o-o-
"""
BRIDGE = """
Ft x-x- x-x- x-x- x-x-
Xs ---- x--- ---- x---
Bd o--- ---- o--- ----
"""
FILL = """
Hh x-x- x-x- ---- ----
Sn ---- R--- RLRL ----
T1 ---- ---- ---- RL--
Ft ---- ---- ---- --RL
Bd o--- ---- o--- ----
"""
BIG_FILL = """
Sn RLRL ---- ---- ----
T1 ---- RLRL ---- ----
T2 ---- ---- RLRL ----
Ft ---- ---- ---- RLRL
Bd o--- o--- o--- o---
"""
END = """
Cr X--- ---- ---- ----
Bd o--- ---- ---- ----
"""
BLOCKS = {
    "I": INTRO,
    "V": VERSE,
    "W": VERSE_PUSH,
    "C": CHORUS,
    "D": CHORUS_RIDE,
    "B": BRIDGE,
    "F": FILL,
    "G": BIG_FILL,
    "E": END,
}


def song(number, title, difficulty, bpm, parts, chords, **extra):
    arrangement = "".join(blocks for _, blocks in parts)
    return Piece(
        id=f"song{number:02}",
        title=title,
        artist="The Demo Tapes",
        difficulty=difficulty,
        tags=["song", "rock"],
        bpm=bpm,
        meter=(4, 4),
        blocks=BLOCKS,
        arrangement=arrangement,
        sections=[(name, len(blocks)) for name, blocks in parts],
        chords=chords,
        style=extra.get("style", "band"),
    )


SONGS = [
    song(
        1,
        "Garage Anthem",
        2,
        112,
        [
            ("Intro", "IIIF"),
            ("Verse", "VVVVVVVF"),
            ("Chorus", "CDCDCDCG"),
            ("Verse 2", "VWVWVWVF"),
            ("Chorus 2", "CDCDCDCG"),
            ("Outro", "DDDE"),
        ],
        "E C D A",
    ),
    song(
        2,
        "Paper Lanterns",
        3,
        96,
        [
            ("Intro", "IIIIIIIF"),
            ("Verse", "VWVWVWVF"),
            ("Chorus", "CDCDCDCG"),
            ("Bridge", "BBBBBBBG"),
            ("Chorus 2", "CDCDCDCG"),
            ("Outro", "VVVE"),
        ],
        "Am F C G",
    ),
    song(
        3,
        "Night Drive",
        4,
        124,
        [
            ("Intro", "IIIF"),
            ("Verse", "WWWWWWWFWWWWWWWF"),
            ("Chorus", "CDCDCDCG"),
            ("Bridge", "BBBBBBBG"),
            ("Verse 2", "WWWWWWWF"),
            ("Chorus 2", "CDCDCDCG"),
            ("Outro", "CDCDCDCGDDDE"),
        ],
        "Em G D C",
    ),
]
