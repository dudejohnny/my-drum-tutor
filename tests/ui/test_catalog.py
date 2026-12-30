from PySide6.QtWidgets import QLineEdit, QTableWidget

from src.store import users
from src.store.model import SongRow
from src.ui.catalog import CatalogFilter, CatalogView, sorted_by, visible_rows


def song_row(id, **values):
    empty = {
        "title": id,
        "artist": "",
        "difficulty": 1,
        "bpm": 100,
        "seconds": 60,
        "backing_kind": "midi",
        "best": None,
        "stars": 0,
        "last_played": None,
        "favourite": False,
        "built_in": True,
        "tags": [],
    }
    return SongRow(id=id, **(empty | values))


ROWS = [
    song_row("alpha", bpm=120, difficulty=1, tags=["beat"]),
    song_row("bravo", artist="Zed", difficulty=3, best=80.0, last_played="2026-12-01"),
    song_row("charlie", difficulty=4, backing_kind="audio", built_in=False, favourite=True),
    song_row("delta", difficulty=2, tags=["exercise"], bpm=60),
]


def ids(**values):
    view = CatalogView(ROWS, CatalogFilter(**values), None, None, None)
    return [row.id for row in visible_rows(view)]


def test_search_and_filters_combine():
    assert ids(search="ZED") == ["bravo"]
    assert ids(search="beat") == ["alpha"]
    assert ids(level="advanced") == ["bravo", "charlie"]
    assert ids(level="advanced", mp3_only=True) == ["charlie"]
    assert ids(level="advanced", not_played=True) == ["charlie"]
    assert ids(library="favourites") == ["charlie"]
    assert ids(library="imported") == ["charlie"]
    assert ids(library="exercises") == ["delta"]
    assert ids(library="recent") == ["bravo"]


def test_every_column_sorts_both_ways():
    assert ids()[0] == "bravo"
    by_bpm = sorted_by(CatalogFilter(), "bpm")
    assert ids(sort=by_bpm.sort, descending=by_bpm.descending)[0] == "delta"
    again = sorted_by(by_bpm, "bpm")
    assert ids(sort=again.sort, descending=again.descending)[0] == "alpha"
    assert ids(sort="best")[0] == "bravo"
    assert ids(sort="title", descending=False) == ["alpha", "bravo", "charlie", "delta"]


def test_the_app_opens_on_the_catalog_and_searches(harness):
    table = harness.screen().widget.findChild(QTableWidget)
    assert table.rowCount() == 35
    assert table.item(0, 1).text() == "First Steps"
    harness.screen().widget.findChild(QLineEdit).setText("paradiddle")
    assert table.rowCount() == 3


def test_a_favourite_is_kept_and_filtered(harness):
    harness.press("☆")
    profile = harness.context.profile
    assert [
        p.favourite for p in users.song_preferences(profile.database, profile.user()).values()
    ]
    harness.press("Favourites")
    assert harness.screen().widget.findChild(QTableWidget).rowCount() == 1
