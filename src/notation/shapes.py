from dataclasses import make_dataclass

Line = make_dataclass(
    "Line", ["x1", "y1", "x2", "y2", "width", "role", "note_id"], frozen=True, slots=True
)
Ellipse = make_dataclass(
    "Ellipse",
    ["x", "y", "rx", "ry", "angle", "filled", "role", "note_id"],
    frozen=True,
    slots=True,
)
Text = make_dataclass(
    "Text", ["x", "y", "text", "size", "role", "note_id", "anchor"], frozen=True, slots=True
)
Path = make_dataclass(
    "Path",
    ["points", "closed", "filled", "width", "role", "note_id"],
    frozen=True,
    slots=True,
)


def line(x1, y1, x2, y2, *, width=0.12, role="stem", note_id=None):
    return Line(x1, y1, x2, y2, width, role, note_id)


def dot(x, y, *, radius=0.17, role="stem", note_id=None):
    return Ellipse(x, y, radius, radius, 0, True, role, note_id)


def path(points, *, width=0.14, closed=False, filled=False, role="stem", note_id=None):
    return Path(tuple(points), closed, filled, width, role, note_id)


def text(x, y, content, *, size=1.3, role="label", note_id=None, anchor="start"):
    return Text(x, y, content, size, role, note_id, anchor)
