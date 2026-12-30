from dataclasses import make_dataclass

Theme = make_dataclass(
    "Theme",
    [
        "window",
        "panel",
        "raised",
        "line",
        "text",
        "dim",
        "accent",
        "on_time",
        "early",
        "late",
        "missed",
        "staff",
        "note",
    ],
    frozen=True,
    slots=True,
)
ThemeRequest = make_dataclass("ThemeRequest", ["theme", "scale"], frozen=True, slots=True)

DARK = Theme(
    "#13151A",
    "#1C1F27",
    "#252932",
    "#2E3340",
    "#EEF0F5",
    "#8B90A0",
    "#8E6BFF",
    "#3DCC7E",
    "#5B9BFF",
    "#F5A33B",
    "#F04D6A",
    "#5A6070",
    "#F2F3F7",
)
LIGHT = Theme(
    "#F4F5F8",
    "#FFFFFF",
    "#ECEDF3",
    "#DADCE6",
    "#151821",
    "#5F6577",
    "#6243D9",
    "#00844F",
    "#2360CA",
    "#BC6200",
    "#D92E46",
    "#A9AFC0",
    "#10131A",
)
BASE_PIXELS = 13
STATE_COLORS = {
    "on_time": "on_time",
    "early": "early",
    "late": "late",
    "soft": "early",
    "loud": "late",
    "missed": "missed",
    "extra": "missed",
}


def theme_named(name, *, system_dark):
    if name == "system":
        return DARK if system_dark else LIGHT
    return LIGHT if name == "light" else DARK


def color_of_state(theme, state):
    return getattr(theme, STATE_COLORS[state]) if state in STATE_COLORS else theme.note


def color_of_score(theme, score):
    if score >= 85:
        return theme.on_time
    return theme.late if score >= 65 else theme.missed


def font_pixels(theme_request):
    return max(8, round(BASE_PIXELS * theme_request.scale / 100))


def style_sheet(theme_request):
    theme = theme_request.theme
    size = font_pixels(theme_request)

    def px(factor):
        return f"{round(size * factor)}px"

    states = "".join(
        f'QLabel[state="{state}"] {{ color: {getattr(theme, field)}; }}\n'
        for state, field in STATE_COLORS.items()
    )
    return f"""
QWidget {{ background: {theme.window}; color: {theme.text}; font-size: {px(1)}; }}
QWidget#bare, QLabel, QCheckBox, QSlider, QScrollArea > QWidget > QWidget {{
    background: transparent; }}
QCheckBox::indicator {{ width: {px(1)}; height: {px(1)}; background: {theme.raised};
    border: 1px solid {theme.staff}; border-radius: {px(0.25)}; }}
QCheckBox::indicator:checked {{ background: {theme.accent}; border-color: {theme.accent}; }}
QLabel#count {{ background: {theme.panel}; border: 2px solid {theme.accent};
    color: {theme.note}; border-radius: {px(1.2)}; font-size: {px(6)}; font-weight: 800; }}
QFrame#card {{ background: {theme.panel}; border: 1px solid {theme.line};
    border-radius: {px(0.9)}; }}
QFrame#header, QFrame#sidebar {{ background: {theme.panel}; border: none; }}
QFrame#rule {{ background: {theme.line}; border: none; }}
QLabel#title {{ font-size: {px(1.85)}; font-weight: 700; }}
QLabel#heading {{ font-size: {px(1.25)}; font-weight: 700; }}
QLabel#bold {{ font-weight: 700; }}
QLabel#dim {{ color: {theme.dim}; }}
QLabel#caption {{ color: {theme.dim}; font-size: {px(0.8)}; font-weight: 700; }}
QLabel#small {{ color: {theme.dim}; font-size: {px(0.82)}; }}
QLabel#value {{ color: {theme.note}; font-size: {px(1.4)}; font-weight: 700; }}
QLabel#big {{ color: {theme.note}; font-size: {px(3.6)}; font-weight: 800; }}
QLabel#huge {{ color: {theme.note}; font-size: {px(5)}; font-weight: 800; }}
QLabel#pill {{ background: {theme.raised}; border-radius: {px(0.8)};
    padding: {px(0.25)} {px(0.8)}; }}
QLabel#badge {{ background: {theme.on_time}; color: {theme.window};
    border-radius: {px(0.8)}; padding: {px(0.25)} {px(0.8)}; font-weight: 700; }}
QLabel#warning {{ color: {theme.late}; }}
QLabel#toast {{ background: {theme.raised}; color: {theme.text};
    border: 1px solid {theme.accent}; border-radius: {px(0.8)};
    padding: {px(0.7)} {px(1.2)}; font-weight: 600; }}
{states}
QPushButton {{ background: {theme.raised}; border: 1px solid {theme.line};
    border-radius: {px(0.6)}; padding: {px(0.45)} {px(0.9)}; font-weight: 600; }}
QPushButton:hover {{ border-color: {theme.accent}; }}
QPushButton:disabled {{ color: {theme.dim}; }}
QPushButton:checked, QPushButton#primary {{ background: {theme.accent}; color: white;
    border-color: {theme.accent}; }}
QPushButton#flat {{ background: transparent; border: none; color: {theme.dim};
    text-align: left; }}
QPushButton#flat:hover {{ color: {theme.text}; }}
QPushButton#flat:checked {{ background: {theme.raised}; color: {theme.text}; }}
QPushButton#link {{ background: transparent; border: none; color: {theme.accent};
    padding: {px(0.2)}; }}
QPushButton#icon {{ padding: {px(0.35)}; }}
QPushButton#chip {{ border-radius: {px(1.1)}; }}
QPushButton#segment {{ border-radius: {px(0.5)}; border-color: transparent; }}
QPushButton#key {{ min-width: {px(3)}; }}
QPushButton#round {{ border-radius: {px(1.8)}; min-width: {px(3.5)}; max-width: {px(3.5)};
    min-height: {px(3.5)}; max-height: {px(3.5)}; padding: 0; font-size: {px(1.4)}; }}
QPushButton#pad {{ padding: {px(0.55)} {px(0.4)}; }}
QPushButton#lit {{ background: {theme.accent}; color: white; padding: {px(0.55)} {px(0.4)};
    border-color: {theme.accent}; }}
QPushButton#next {{ text-align: left; padding: {px(1.2)}; font-size: {px(1.15)}; }}
QPushButton#nextmain {{ text-align: left; padding: {px(1.2)}; font-size: {px(1.15)};
    background: {theme.accent}; color: white; border-color: {theme.accent}; }}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{ background: {theme.raised};
    border: 1px solid {theme.line}; border-radius: {px(0.6)};
    padding: {px(0.35)} {px(0.7)}; selection-background-color: {theme.accent}; }}
QComboBox QAbstractItemView {{ background: {theme.panel};
    selection-background-color: {theme.accent}; }}
QMenu {{ background: {theme.panel}; border: 1px solid {theme.line}; }}
QMenu::item {{ padding: {px(0.4)} {px(1.4)}; }}
QMenu::item:selected {{ background: {theme.accent}; color: white; }}
QTableWidget {{ background: {theme.window}; border: none; gridline-color: {theme.line};
    selection-background-color: {theme.raised}; selection-color: {theme.text}; }}
QTableWidget::item {{ border-bottom: 1px solid {theme.line}; padding: {px(0.3)}; }}
QHeaderView::section {{ background: {theme.window}; color: {theme.dim}; border: none;
    border-bottom: 1px solid {theme.staff}; padding: {px(0.4)}; font-size: {px(0.8)};
    font-weight: 700; }}
QSlider::groove:horizontal {{ height: {px(0.3)}; background: {theme.line};
    border-radius: {px(0.15)}; }}
QSlider::sub-page:horizontal {{ background: {theme.accent}; }}
QSlider::handle:horizontal {{ background: white; border: 1px solid {theme.staff};
    width: {px(1)}; margin: -{px(0.4)} 0; border-radius: {px(0.5)}; }}
QScrollBar:vertical {{ background: transparent; width: {px(0.7)}; }}
QScrollBar::handle:vertical {{ background: {theme.line}; border-radius: {px(0.3)}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollArea {{ border: none; background: transparent; }}
QToolTip {{ background: {theme.panel}; color: {theme.text}; border: 1px solid {theme.line}; }}
"""
