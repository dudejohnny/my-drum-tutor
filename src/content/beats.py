from src.content.patterns import Piece

EIGHTS = "Hh x-x- x-x- x-x- x-x-"
BACKBEAT = "Sn ---- x--- ---- x---"


def beat(number, title, difficulty, bpm, groove, fill, *, tags=(), meter=(4, 4), **extra):
    return Piece(
        id=f"beat{number:02}",
        title=title,
        artist="Practice Pack",
        difficulty=difficulty,
        tags=["beat", *tags],
        bpm=bpm,
        meter=meter,
        blocks={"A": groove, "F": fill},
        arrangement=extra.pop("arrangement", "AAAAAAAF"),
        sections=extra.pop("sections", [("Groove", 7), ("Fill", 1)]),
        chords=extra.pop("chords", "Am F C G"),
        style=extra.pop("style", "rock"),
    )


def rock(kick, *, hats=EIGHTS, snare=BACKBEAT):
    return f"{hats}\n{snare}\n{kick}"


FILL_SNARE = """
Hh x-x- x-x- ---- ----
Sn ---- R--- RLRL RLRL
Bd o--- ---- o--- ----
"""
FILL_TOMS = """
Sn RLRL ---- ---- ----
T1 ---- RLRL ---- ----
T2 ---- ---- RLRL ----
Ft ---- ---- ---- RLRL
Bd o--- o--- o--- o---
"""
FILL_EIGHTHS = """
Sn R-L- R-L- ---- ----
T1 ---- ---- R-L- ----
Ft ---- ---- ---- R-L-
Bd o--- ---- o--- ----
"""
FILL_QUARTERS = """
Sn R--- L--- R--- L---
Bd o--- o--- o--- o---
"""

BEATS = [
    beat(1, "First Steps", 1, 80, rock("Bd o--- ---- o--- ----"), FILL_QUARTERS),
    beat(2, "Backbeat Basics", 1, 92, rock("Bd o--- ---- o-o- ----"), FILL_QUARTERS),
    beat(
        3,
        "Four on the Floor",
        1,
        100,
        rock("Bd o--- o--- o--- o---"),
        FILL_EIGHTHS,
        chords="Dm Dm Bb C",
    ),
    beat(4, "Kick Doubles", 1, 90, rock("Bd o-o- ---- o-o- ----"), FILL_EIGHTHS),
    beat(
        5,
        "Open Door",
        1,
        96,
        """
Hh x-x- x-x- x-x- x---
Ho ---- ---- ---- --x-
Sn ---- x--- ---- x---
Bd o--- ---- o-o- ----
""",
        FILL_EIGHTHS,
        chords="Em C G D",
    ),
    beat(
        6,
        "Ride Along",
        2,
        100,
        """
Rd x-x- x-x- x-x- x-x-
Hf ---- x--- ---- x---
Sn ---- x--- ---- x---
Bd o--- ---- o-o- ----
""",
        FILL_SNARE,
        chords="C Am F G",
    ),
    beat(7, "Off the Beat", 2, 94, rock("Bd o--- --o- --o- ----"), FILL_SNARE),
    beat(
        8,
        "Crash Landing",
        2,
        104,
        """
Cr X--- ---- ---- ----
Hh --x- x-x- x-x- x-x-
Sn ---- x--- ---- x---
Bd o--- ---- o-o- --o-
""",
        FILL_TOMS,
        chords="E G A E",
    ),
    beat(
        9,
        "Waltz Time",
        2,
        108,
        """
Hh x-x- x-x- x-x-
Sn ---- x--- x---
Bd o--- ---- ----
""",
        """
Sn ---- R-L- ----
T1 ---- ---- RLRL
Bd o--- o--- o---
""",
        meter=(3, 4),
        chords="G Em C D",
    ),
    beat(
        10,
        "Six Eight Sway",
        2,
        90,
        """
Hh x-x- x- x-x- x-
Sn ---- -- x--- --
Bd o--- -- ---- o-
""",
        """
Sn R-L- R- ---- --
T1 ---- -- R-L- --
Ft ---- -- ---- R-
Bd o--- -- o--- --
""",
        meter=(6, 8),
        chords="Am G F E",
    ),
    beat(
        11,
        "Shuffle Street",
        2,
        96,
        """
Hh x-x x-x x-x x-x
Sn --- x-- --- x--
Bd o-- --- o-- ---
""",
        """
Sn RLR LRL --- ---
T1 --- --- RLR ---
Ft --- --- --- LRL
Bd o-- o-- o-- o--
""",
        tags=("shuffle", "triplets"),
        chords="A D A E",
    ),
    beat(
        12,
        "Sixteenth Street",
        3,
        88,
        """
Hh xxxx xxxx xxxx xxxx
Sn ---- x--- ---- x---
Bd o--- ---- o-o- ----
""",
        FILL_TOMS,
    ),
    beat(
        13,
        "Accent the Positive",
        3,
        90,
        """
Hh X-x- X-x- X-x- X-x-
Sn ---- x--g ---- x--g
Bd o--- ---- o-o- ----
""",
        FILL_SNARE,
        chords="Dm G C F",
    ),
    beat(
        14,
        "Ghost Town",
        3,
        86,
        """
Hh x-x- x-x- x-x- x-x-
Sn ---g X--g -g-- X--g
Bd o--- ---- o-o- ----
""",
        FILL_SNARE,
        chords="Em7 A7 Em7 A7",
    ),
    beat(
        15,
        "Half Time Haze",
        3,
        140,
        """
Rd x-x- x-x- x-x- x-x-
Xs ---- ---- x--- ----
Bd o--- --o- ---- --o-
""",
        FILL_TOMS,
        chords="Fm Db Ab Eb",
    ),
    beat(
        16,
        "Bell Ringer",
        3,
        102,
        """
Bl x--- x--- x--- x---
Rd --x- --x- --x- --x-
Sn ---- x--- ---- x---
Bd o--o --o- o--o --o-
""",
        FILL_TOMS,
        chords="D C G D",
    ),
    beat(
        17,
        "Funk No. 7",
        4,
        98,
        """
Hh xxxx xxxx xxx- xxxx
Ho ---- ---- ---x ----
Sn ---- X--g -g-g X--g
Bd o-o- ---- --o- -o--
""",
        FILL_TOMS,
        chords="Em7 Em7 A7 A7",
    ),
    beat(
        18,
        "Double Trouble",
        4,
        92,
        """
Rd x--- x--- x--- x---
Sn ---- x--- ---- x---
Bd RLRL RLRL RLRL RLRL
""",
        """
Sn RLRL RLRL ---- ----
Ft ---- ---- RLRL RLRL
Bd R-L- R-L- R-L- R-L-
""",
        tags=("double bass",),
        chords="Em F Em D",
    ),
    beat(
        19,
        "Triplet Rain",
        4,
        90,
        """
Hh xxx xxx xxx xxx
Sn --- x-- --- x--
Bd o-- --- o-o ---
""",
        """
Sn RLR --- LRL ---
T1 --- LRL --- ---
Ft --- --- --- RLR
Bd o-- o-- o-- o--
""",
        tags=("triplets",),
        chords="Cm Ab Eb Bb",
    ),
    beat(
        20,
        "Linear Lines",
        4,
        96,
        """
Hh x-x- -x-x x-x- -x-x
Sn ---- x--- ---- x---
Bd -o-o --o- -o-o --o-
""",
        """
Sn R--L --R- -L-- ----
T1 -R-- L--- R--- ----
Ft ---- ---- ---- RLRL
Bd --o- -o-o --oo ----
""",
        chords="Gm Eb Bb F",
    ),
]
