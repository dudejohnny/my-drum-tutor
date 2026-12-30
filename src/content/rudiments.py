from src.content.patterns import Piece

PREP = "Sn R--- L--- R--- L---"


def rudiment(number, title, difficulty, bpm, block, *, prep=False):
    return Piece(
        id=f"rudiment{number:02}",
        title=title,
        artist="Exercises",
        difficulty=difficulty,
        tags=["rudiment", "exercise"],
        bpm=bpm,
        meter=(4, 4),
        blocks={"P": PREP, "A": block},
        arrangement="PAAAAAAA" if prep else "AAAAAAAA",
        sections=[("Warm-up", 8)],
    )


RUDIMENTS = [
    rudiment(1, "Single Stroke Roll", 1, 80, "Sn RLRL RLRL RLRL RLRL"),
    rudiment(2, "Double Stroke Roll", 1, 80, "Sn RRLL RRLL RRLL RRLL"),
    rudiment(3, "Single Paradiddle", 2, 80, "Sn >RLRR >LRLL >RLRR >LRLL"),
    rudiment(4, "Double Paradiddle", 2, 80, "Sn >RLRLRR >LRLRLL >RLRLRR >LRLRLL"),
    rudiment(5, "Paradiddle-diddle", 3, 80, "Sn >RLRRLL >RLRRLL >RLRRLL >RLRRLL"),
    rudiment(6, "Five Stroke Roll", 2, 72, "Sn RRLL >R--- LLRR >L---"),
    rudiment(7, "Six Stroke Roll", 3, 72, "Sn >RLLRR>L >RLLRR>L >RLLRR>L >RLLRR>L"),
    rudiment(
        8,
        "Multiple Bounce Roll",
        2,
        70,
        "Sn zzzz zzzz zzzz R---\nSt R--- L--- R--- ----",
    ),
    rudiment(9, "Flam", 2, 76, "Sn f--- f--- f--- f---\nSt R--- L--- R--- L---", prep=True),
    rudiment(10, "Flam Accent", 3, 76, "Sn fxx fxx fxx fxx\nSt RLR LRL RLR LRL", prep=True),
    rudiment(
        11, "Flam Tap", 3, 72, "Sn fxfx fxfx fxfx fxfx\nSt RRLL RRLL RRLL RRLL", prep=True
    ),
    rudiment(12, "Drag", 3, 72, "Sn d--- d--- d--- d---\nSt R--- L--- R--- L---", prep=True),
]
