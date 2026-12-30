import re
from dataclasses import fields

import pytest

from src.__main__ import main
from src.ui.theme import DARK, LIGHT, ThemeRequest, style_sheet


@pytest.mark.parametrize("theme", [DARK, LIGHT])
def test_the_style_sheet_uses_every_theme_color(theme):
    sheet = style_sheet(ThemeRequest(theme, 100))
    unused = [f.name for f in fields(theme) if getattr(theme, f.name) not in sheet]
    assert unused == []


def test_the_style_sheet_scales_with_the_interface():
    small = style_sheet(ThemeRequest(DARK, 100))
    large = style_sheet(ThemeRequest(DARK, 150))
    pattern = r"QWidget \{[^}]*font-size: (\d+)px"
    assert int(re.search(pattern, large)[1]) == 20
    assert int(re.search(pattern, small)[1]) == 13


def test_the_smoke_run_opens_a_window_and_returns(home, monkeypatch):
    monkeypatch.setattr("sys.argv", ["my-drum-tutor", "--smoke"])
    main()
    assert (home / "library" / "tutor.db").exists()
    assert len(list((home / "library" / "songs").iterdir())) == 35
