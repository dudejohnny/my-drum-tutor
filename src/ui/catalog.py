from dataclasses import make_dataclass, replace
from datetime import date, datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
)

from src.judging.score import stars_of
from src.ui.plots import LineData, line_plot, percent_bar
from src.ui.theme import color_of_score
from src.ui.widgets import (
    Screen,
    box,
    button,
    clear,
    clock_text,
    column,
    label,
    primary,
    row,
    rule,
    scroll,
    stars,
)

CatalogFilter = make_dataclass(
    "CatalogFilter",
    [
        ("library", str, "all"),
        ("search", str, ""),
        ("level", str, None),
        ("mp3_only", bool, False),
        ("not_played", bool, False),
        ("sort", str, "last_played"),
        ("descending", bool, True),
    ],
    frozen=True,
    slots=True,
)
CatalogSetup = make_dataclass(
    "CatalogSetup",
    [
        "theme",
        "on_filter",
        "on_select",
        "on_practice",
        "on_listen",
        "on_weakest",
        "on_favourite",
        "on_import",
        "on_navigate",
        "on_switch_user",
        "on_edit",
        "on_backing",
        "on_remove",
    ],
    frozen=True,
    slots=True,
)
CatalogView = make_dataclass(
    "CatalogView",
    ["rows", "catalog_filter", "detail", "user", "device"],
    frozen=True,
    slots=True,
)
SongDetailView = make_dataclass(
    "SongDetailView",
    [
        "row",
        "meter",
        "bar_count",
        "best_by_tempo",
        "trend",
        "run_count",
        "section_scores",
        "weakest",
        "drum_chart",
        "backing",
    ],
    frozen=True,
    slots=True,
)

LIBRARIES = [
    ("all", "All songs"),
    ("favourites", "Favourites"),
    ("recent", "Recently played"),
    ("exercises", "Exercises"),
    ("imported", "Imported"),
]
LEVELS = {"beginner": [1], "intermediate": [2], "advanced": [3, 4]}
COLUMNS = [
    ("favourite", "★"),
    ("title", "TITLE"),
    ("artist", "ARTIST"),
    ("difficulty", "LEVEL"),
    ("bpm", "BPM"),
    ("seconds", "LENGTH"),
    ("backing_kind", "BACKING"),
    ("best", "BEST"),
    ("last_played", "LAST PLAYED"),
]
BACKINGS = {"midi": "MIDI", "audio": "MP3", "none": "Click"}


def in_library(song_row, library):
    match library:
        case "favourites":
            return song_row.favourite
        case "recent":
            return song_row.last_played is not None
        case "exercises":
            return "exercise" in song_row.tags
        case "imported":
            return not song_row.built_in
    return True


def matches(song_row, catalog_filter):
    words = [song_row.title, song_row.artist, *song_row.tags]
    level = catalog_filter.level
    return (
        in_library(song_row, catalog_filter.library)
        and catalog_filter.search.casefold() in " ".join(words).casefold()
        and (level is None or song_row.difficulty in LEVELS[level])
        and (not catalog_filter.mp3_only or song_row.backing_kind == "audio")
        and (not catalog_filter.not_played or song_row.last_played is None)
    )


def sort_value(song_row, sort):
    value = getattr(song_row, sort)
    if isinstance(value, str):
        return value.casefold()
    if sort == "last_played":
        return ""
    return -1 if value is None else value


def visible_rows(catalog_view):
    catalog_filter = catalog_view.catalog_filter
    found = [r for r in catalog_view.rows if matches(r, catalog_filter)]
    sort = "last_played" if catalog_filter.library == "recent" else catalog_filter.sort
    descending = True if catalog_filter.library == "recent" else catalog_filter.descending
    return sorted(found, key=lambda r: sort_value(r, sort), reverse=descending)


def sorted_by(catalog_filter, sort):
    if catalog_filter.sort == sort:
        return replace(catalog_filter, descending=not catalog_filter.descending)
    descending = sort in ("favourite", "best", "last_played")
    return replace(catalog_filter, sort=sort, descending=descending)


def day_text(started_at):
    if started_at is None:
        return "Never"
    day = datetime.fromisoformat(started_at).date()
    ago = (date.today() - day).days
    if ago <= 1:
        return ["Today", "Yesterday"][max(0, ago)]
    return f"{ago} days ago" if ago < 7 else f"{day.day} {day:%b}"


def star_text(count):
    return "★" * count + "☆" * (3 - count)


def cell_texts(song_row):
    best = (
        "—" if song_row.best is None else f"{star_text(song_row.stars)}  {song_row.best:.0f}%"
    )
    return [
        "★" if song_row.favourite else "☆",
        song_row.title,
        song_row.artist,
        "▮" * song_row.difficulty + "▯" * (4 - song_row.difficulty),
        f"{song_row.bpm:.0f}",
        clock_text(song_row.seconds),
        BACKINGS[song_row.backing_kind],
        best,
        day_text(song_row.last_played),
    ]


def make_table(catalog_setup, on_row, on_sort):
    table = QTableWidget(0, len(COLUMNS))
    table.setHorizontalHeaderLabels([title for _, title in COLUMNS])
    table.verticalHeader().hide()
    table.verticalHeader().setDefaultSectionSize(46)
    table.setShowGrid(False)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    header = table.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
    header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    header.setHighlightSections(False)
    header.sectionClicked.connect(lambda i: on_sort(COLUMNS[i][0]))
    table.cellClicked.connect(on_row)
    table.cellDoubleClicked.connect(lambda i, j: catalog_setup.on_practice())
    return table


def detail_panel(catalog_setup, detail):
    theme = catalog_setup.theme
    song_row = detail.row
    figures = [
        ("BPM", f"{song_row.bpm:.0f}"),
        ("Length", clock_text(song_row.seconds)),
        ("Bars", str(detail.bar_count)),
        ("Level", f"{song_row.difficulty} / 4"),
    ]
    subtitle = " · ".join([song_row.artist or "Unknown artist", *song_row.tags, detail.meter])
    yield label(song_row.title, role="title", wrap=True)
    yield label(subtitle, role="dim", wrap=True)
    yield row(*(column(label(n, role="small"), label(v, role="bold")) for n, v in figures))
    yield row(
        primary("Practice", catalog_setup.on_practice),
        button("Listen", catalog_setup.on_listen),
        button("★" if song_row.favourite else "☆", catalog_setup.on_favourite, tip="Favourite"),
    )
    yield label("YOUR PROGRESS", role="caption")
    if song_row.best is None:
        yield label("No finished run of the whole song yet.", role="dim", wrap=True)
    else:
        runs = f"{detail.run_count} run" + ("s" if detail.run_count != 1 else "")
        yield row(
            label(f"{song_row.best:.0f}%", role="value"), stars(song_row.stars, theme), None
        )
        yield label(f"best score · {runs}", role="small")
        yield line_plot(LineData(theme, detail.trend, 0, 100, []), height=70)
        for tempo_best in detail.best_by_tempo:
            yield row(
                label(f"{tempo_best.bpm:.0f} BPM"),
                None,
                stars(stars_of(tempo_best.score), theme, size=12),
                label(f"{tempo_best.score:.0f}%"),
            )
    yield rule()
    yield label("SECTIONS", role="caption")
    for section_score in detail.section_scores:
        section, score = section_score.section, section_score.score
        name = label(section.name)
        name.setFixedWidth(84)
        bars = label(f"bars {section.first_bar + 1}–{section.last_bar + 1}", role="small")
        bars.setFixedWidth(72)
        color = color_of_score(theme, score or 0)
        shown = label("—" if score is None else f"{score:.0f}%", role="small")
        shown.setFixedWidth(34)
        yield row(name, bars, percent_bar(theme, score, color), shown)
    if detail.weakest:
        yield button(
            f"Practice weakest section · {detail.weakest.section.name}",
            catalog_setup.on_weakest,
        )
    yield None
    yield label(f"Drum chart: {detail.drum_chart} · Backing: {detail.backing}", role="small")
    yield row(
        button("Edit details…", catalog_setup.on_edit, role="link"),
        button("Replace backing…", catalog_setup.on_backing, role="link"),
        button("Remove", catalog_setup.on_remove, role="link"),
        None,
        spacing=4,
    )


def make_catalog(catalog_setup):
    theme = catalog_setup.theme
    view = None
    shown_rows = []

    sidebar_layout = column(spacing=4, margins=12)
    sidebar = box(sidebar_layout, role="sidebar")
    sidebar.setFixedWidth(210)
    heading = label("All songs", role="title")
    search = QLineEdit()
    search.setPlaceholderText("Search title, artist, tag")
    search.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
    search.setMaximumWidth(320)
    search.textChanged.connect(lambda text: change(search=text))
    chips_layout = row(spacing=8)
    detail_layout = column(spacing=9, margins=18)
    detail_area = scroll(box(detail_layout, role="sidebar"))
    detail_area.setFixedWidth(340)

    def change(**values):
        catalog_setup.on_filter(replace(view.catalog_filter, **values))

    def clicked(i, j):
        song_row = shown_rows[i]
        catalog_setup.on_select(song_row.id)
        if COLUMNS[j][0] == "favourite":
            catalog_setup.on_favourite()

    table = make_table(
        catalog_setup,
        clicked,
        lambda sort: catalog_setup.on_filter(sorted_by(view.catalog_filter, sort)),
    )
    middle = column(
        row(heading, None, search, primary("Import MIDI…", catalog_setup.on_import)),
        chips_layout,
        table,
        spacing=12,
        margins=20,
    )
    widget = box(row(sidebar, middle, detail_area, spacing=0))

    def show_sidebar():
        clear(sidebar_layout)
        sidebar_layout.addWidget(label("◉  My Drum Tutor", role="heading"))
        sidebar_layout.addSpacing(12)
        sidebar_layout.addWidget(label("LIBRARY", role="caption"))
        for name, title in LIBRARIES:
            count = sum(in_library(r, name) for r in view.rows)
            item = button(
                f"{title}   {count}", lambda name=name: change(library=name), role="flat"
            )
            item.setCheckable(True)
            item.setChecked(name == view.catalog_filter.library)
            sidebar_layout.addWidget(item)
        sidebar_layout.addSpacing(8)
        sidebar_layout.addWidget(label("PROGRESS", role="caption"))
        for name, title in [
            ("free", "Free play"),
            ("history", "History"),
            ("statistics", "Statistics"),
        ]:
            sidebar_layout.addWidget(
                button(title, lambda name=name: catalog_setup.on_navigate(name), role="flat")
            )
        sidebar_layout.addStretch()
        sidebar_layout.addWidget(label(f"Playing: {view.user.current.name}", role="bold"))
        for user in view.user.users:
            if user.id != view.user.current.id:
                sidebar_layout.addWidget(
                    button(
                        f"Switch to {user.name}",
                        lambda user=user: catalog_setup.on_switch_user(user),
                        role="flat",
                    )
                )
        sidebar_layout.addWidget(rule())
        dot = theme.on_time if view.device.connected else theme.missed
        device = label(f'<span style="color:{dot}">●</span>  {view.device.name}', role="small")
        sidebar_layout.addWidget(device)
        sidebar_layout.addWidget(
            button("Settings", lambda: catalog_setup.on_navigate("settings"), role="flat")
        )

    def show_chips():
        clear(chips_layout)
        current = view.catalog_filter
        chips = [("All", current.level is None and not current.mp3_only, {"level": None})]
        chips[0][2].update(mp3_only=False, not_played=False)
        chips += [(name.title(), current.level == name, {"level": name}) for name in LEVELS]
        chips.append(("With MP3 backing", current.mp3_only, {"mp3_only": not current.mp3_only}))
        chips.append(
            ("Not played yet", current.not_played, {"not_played": not current.not_played})
        )
        for text, checked, values in chips:
            chip = button(text, lambda values=values: change(**values), role="chip")
            chip.setCheckable(True)
            chip.setChecked(checked and not (text == "All" and current.not_played))
            chips_layout.addWidget(chip)
        chips_layout.addStretch()

    def show_table():
        nonlocal shown_rows
        shown_rows = visible_rows(view)
        table.setRowCount(len(shown_rows))
        selected = view.detail.row.id if view.detail else None
        for i, song_row in enumerate(shown_rows):
            for j, text in enumerate(cell_texts(song_row)):
                item = QTableWidgetItem(text)
                if COLUMNS[j][0] in ("favourite", "best"):
                    item.setForeground(table.palette().windowText())
                table.setItem(i, j, item)
            if song_row.id == selected:
                table.selectRow(i)

    def show_detail():
        clear(detail_layout)
        if view.detail is None:
            detail_layout.addWidget(label("Select a song.", role="dim"))
            detail_layout.addStretch()
            return
        for item in detail_panel(catalog_setup, view.detail):
            if item is None:
                detail_layout.addStretch()
            elif hasattr(item, "setFixedWidth"):
                detail_layout.addWidget(item)
            else:
                detail_layout.addLayout(item)

    def show(catalog_view):
        nonlocal view
        view = catalog_view
        title = dict(LIBRARIES)[view.catalog_filter.library]
        heading.setText(title)
        show_sidebar()
        show_chips()
        show_table()
        show_detail()

    return Screen(widget, show)
