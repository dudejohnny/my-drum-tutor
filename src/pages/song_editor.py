from dataclasses import replace

from src.context import Route
from src.pages.chart_editing import Draft, FieldChange, changed
from src.pages.drafting import workbench_view
from src.pages.listening import make_listening
from src.store import archive, songs
from src.store.model import NewSong
from src.ui.dialogs import (
    ConfirmRequest,
    PathRequest,
    ask_open_path,
    ask_save_path,
    confirm,
)
from src.ui.song_editor import EditorSetup, EditorView, make_song_editor
from src.ui.widgets import Screen

AUDIO_PATTERN = "Audio files (*.mp3 *.wav *.flac *.m4a *.ogg)"
QUIET = {"title", "artist", "difficulty", "tags"}


def open_page(context, song_id):
    library = context.places.library
    song_ref = songs.SongRef(library, song_id)
    outcome = songs.load_song(song_ref)
    if outcome.problem:
        context.shell.toast(outcome.problem)
        context.go(Route("catalog"))
        return context.shell.screen()
    loaded = outcome.value
    draft = Draft(loaded.details, loaded.source, loaded.chart, songs.chart_bytes(song_ref))

    def view():
        audio = draft.details.audio_name if draft.details.backing_kind == "audio" else None
        source = draft.audio_source.name if draft.audio_source else audio
        return EditorView(workbench_view(context, draft, draft.details.title), source)

    def change(name, value):
        nonlocal draft
        listening.stop()
        before = draft.details.recipe.sections
        draft = changed(draft, FieldChange(name, value))
        songs.save_details(library, draft.details)
        resized = name == "sections" and len(value) != len(before)
        if name == "part" or resized:
            screen.show(view())
        elif name not in QUIET:
            screen.refresh(view())

    def done():
        context.go(Route("catalog"))

    def attach():
        nonlocal draft
        path = ask_open_path(PathRequest(screen.widget, "Audio file", AUDIO_PATTERN, ""))
        if not path:
            return
        listening.stop()
        attached = songs.attach_audio(library, NewSong(draft.details, None, path))
        if attached.problem:
            context.shell.toast(attached.problem)
            return
        draft = replace(draft, details=attached.value)
        context.go(Route("align", song_id))

    def export():
        name = f"{draft.details.title}.drumsong"
        pattern = "Song file (*.drumsong)"
        path = ask_save_path(PathRequest(screen.widget, "Export song", pattern, name))
        if path:
            exported = archive.export_song(archive.ExportRequest(song_ref, path))
            context.shell.toast(exported.problem or f"Saved {path.name}")

    def remove():
        title = draft.details.title
        text = "The song and every user's history of it are deleted."
        if confirm(ConfirmRequest(screen.widget, f"Remove “{title}”?", text, "Remove")):
            listening.stop()
            songs.remove_song(context.profile.database, song_ref)
            done()

    listening = make_listening(context, lambda tick: screen.preview.playhead(tick))

    def listen():
        stored = songs.load_song(song_ref).value
        listening.toggle(replace(draft, audio_source=stored.audio_path))

    screen = make_song_editor(
        EditorSetup(
            context.theme(),
            change,
            listen,
            done,
            attach,
            lambda: context.go(Route("align", song_id)),
            export,
            remove,
        )
    )
    screen.show(view())
    return Screen(
        screen.widget, frame=listening.frame, actions={"back": done}, close=listening.stop
    )
