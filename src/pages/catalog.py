from dataclasses import replace

from src.chart.model import BarRange
from src.context import PracticeRoute, Route
from src.pages.common import device_view, switch_user, user_view
from src.stats.bests import best_by_tempo, counted, trend
from src.stats.weak_spots import WeakInput, section_scores, weak_section
from src.store import history, songs, users
from src.store.model import RunQuery, SongPreference
from src.ui.catalog import (
    CatalogFilter,
    CatalogSetup,
    CatalogView,
    SongDetailView,
    make_catalog,
    visible_rows,
)
from src.ui.dialogs import (
    ConfirmRequest,
    PathRequest,
    ask_open_path,
    confirm,
)
from src.ui.widgets import Screen

MIDI_PATTERN = "MIDI files and songs (*.mid *.midi *.drumsong)"


def open_page(context, argument):
    profile = context.profile
    database, library = profile.database, context.places.library
    catalog_filter = context.memory.catalog_filter or CatalogFilter()
    selected = context.memory.selected_song
    detail = None
    rows = []

    def load_rows():
        nonlocal rows
        found = songs.list_songs(library)
        row_input = songs.RowInput(
            found.songs,
            history.runs(database, RunQuery(user_id=profile.user().id)),
            users.song_preferences(database, profile.user()),
            profile.preferences().strictness,
        )
        rows = list(songs.song_rows(row_input))
        return found.problems

    def detail_of(song_row):
        outcome = songs.load_song(songs.SongRef(library, song_row.id))
        if outcome.problem:
            context.shell.toast(outcome.problem)
            return None
        loaded = outcome.value
        runs = history.runs(database, RunQuery(profile.user().id, song_row.id))
        strictness = profile.preferences().strictness
        weak_input = WeakInput(runs, loaded.chart)
        details = loaded.details
        part = details.part
        drum_chart = f"MIDI channel {part.channel + 1}" if part else "MIDI"
        backing = {"midi": "MIDI tracks", "audio": details.audio_name, "none": "click only"}
        return SongDetailView(
            song_row,
            details.meter,
            details.bar_count,
            best_by_tempo(runs, strictness),
            trend(runs, strictness),
            len(counted(runs, strictness)),
            list(section_scores(weak_input)),
            weak_section(weak_input),
            drum_chart,
            backing[details.backing_kind],
        )

    def view():
        return CatalogView(
            rows, catalog_filter, detail, user_view(context), device_view(context)
        )

    def select(song_id):
        nonlocal selected, detail
        selected = context.memory.selected_song = song_id
        found = next((r for r in rows if r.id == song_id), None)
        detail = detail_of(found) if found else None
        screen.show(view())

    def refresh():
        nonlocal selected
        for problem in load_rows():
            context.shell.toast(problem)
        if not any(r.id == selected for r in rows):
            first = next(iter(visible_rows(view())), None)
            selected = first.id if first else None
        select(selected)

    def filtered(changed):
        nonlocal catalog_filter
        catalog_filter = context.memory.catalog_filter = changed
        screen.show(view())

    def practise(*, mode=None, loop=None):
        if selected:
            context.go(Route("practice", PracticeRoute(selected, mode=mode, loop=loop)))

    def weakest():
        section = detail.weakest.section
        practise(loop=BarRange(section.first_bar, section.last_bar))

    def favourite():
        preferences = users.song_preferences(database, profile.user())
        found = preferences.get(selected, SongPreference(selected))
        users.save_song_preference(
            database, profile.user(), replace(found, favourite=not found.favourite)
        )
        refresh()

    def import_file():
        path = ask_open_path(PathRequest(screen.widget, "Import", MIDI_PATTERN, ""))
        if path:
            context.go(Route("drop", [path]))

    def remove():
        title = detail.row.title
        text = "The song and every user's history of it are deleted."
        if confirm(ConfirmRequest(screen.widget, f"Remove “{title}”?", text, "Remove")):
            songs.remove_song(database, songs.SongRef(library, selected))
            refresh()

    catalog_setup = CatalogSetup(
        theme=context.theme(),
        on_filter=filtered,
        on_select=select,
        on_practice=practise,
        on_listen=lambda: practise(mode="listen"),
        on_weakest=weakest,
        on_favourite=favourite,
        on_import=import_file,
        on_navigate=lambda name: context.go(Route(name)),
        on_switch_user=lambda user: switch_user(context, user),
        on_edit=lambda: context.go(Route("editor", selected)),
        on_backing=lambda: context.go(Route("align", selected)),
        on_remove=remove,
    )
    made = make_catalog(catalog_setup)
    screen = Screen(made.widget, made.show, actions={"enter": practise})
    refresh()
    return screen
