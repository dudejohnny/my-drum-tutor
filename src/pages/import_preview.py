from dataclasses import replace
from datetime import datetime

from src.chart.derive import default_recipe
from src.chart.midi_reader import read_midi
from src.chart.model import ReadRequest
from src.context import Route
from src.pages.chart_editing import Draft, FieldChange, changed, drafted
from src.pages.drafting import workbench_view
from src.pages.listening import make_listening
from src.store import archive, songs
from src.store.model import NewSong, SongDetails
from src.ui.dialogs import PathRequest, ask_open_path
from src.ui.import_preview import ImportSetup, ImportView, make_import_preview
from src.ui.widgets import Screen

AUDIO_PATTERN = "Audio files (*.mp3 *.wav *.flac *.m4a *.ogg)"
NOTES_PER_SECOND = [2.5, 4.5, 7.0]
REBUILDS = {"part", "backing_kind"}


def difficulty_of(draft):
    rate = len(draft.chart.notes) / max(1.0, draft.details.seconds)
    return 1 + sum(rate > limit for limit in NOTES_PER_SECOND)


def new_draft(source, data, *, stem):
    artist, _, rest = stem.partition(" - ")
    title = source.title or rest or artist
    details = SongDetails(
        id=songs.new_id(),
        title=title,
        artist=artist if rest else "",
        added_at=datetime.now().isoformat(timespec="seconds"),
        backing_kind="midi" if source.backing_notes else "none",
        recipe=default_recipe(source),
    )
    draft = drafted(Draft(details, source, None, data))
    return replace(draft, details=replace(draft.details, difficulty=difficulty_of(draft)))


def open_page(context, paths):
    library = context.places.library
    first, *rest = paths

    def leave():
        if rest:
            context.go(Route("drop", rest))
        else:
            context.go(Route("catalog"))

    def abandon(problem):
        context.shell.toast(problem)
        leave()
        return context.shell.screen()

    if first.suffix.lower() == ".drumsong":
        outcome = archive.import_song(archive.ImportRequest(library, first))
        if not outcome.problem:
            context.memory.selected_song = outcome.value.id
        return abandon(outcome.problem or f"Added “{outcome.value.title}”.")
    try:
        data = first.read_bytes()
    except OSError:
        return abandon(f"{first.name} cannot be opened.")
    outcome = read_midi(ReadRequest(data))
    if outcome.value is None:
        return abandon(outcome.problem)
    draft = new_draft(outcome.value, data, stem=first.stem)

    def view():
        tracks = len(draft.source.parts)
        subtitle = f"{first.name} · {tracks} part{'s' if tracks != 1 else ''}"
        audio_name = draft.audio_source.name if draft.audio_source else None
        can_add = draft.source.part is not None and bool(draft.chart.notes)
        return ImportView(workbench_view(context, draft, subtitle), audio_name, can_add)

    def change(name, value):
        nonlocal draft
        listening.stop()
        draft = changed(draft, FieldChange(name, value))
        if name in REBUILDS:
            screen.show(view())
        elif name not in {"title", "artist", "difficulty"}:
            screen.refresh(view())

    def choose_audio():
        nonlocal draft
        path = ask_open_path(PathRequest(screen.widget, "Audio file", AUDIO_PATTERN, ""))
        if path:
            draft = replace(draft, audio_source=path)
            change("backing_kind", "audio")
        else:
            screen.show(view())

    def add():
        listening.stop()
        audio = draft.audio_source if draft.details.backing_kind == "audio" else None
        added = songs.add_song(library, NewSong(draft.details, draft.data, audio))
        if added.problem:
            context.shell.toast(added.problem)
            return
        context.memory.selected_song = added.value.id
        if audio:
            context.go(Route("align", added.value.id))
        else:
            leave()

    listening = make_listening(context, lambda tick: screen.preview.playhead(tick))
    screen = make_import_preview(
        ImportSetup(
            theme=context.theme(),
            on_change=change,
            on_listen=lambda: listening.toggle(draft),
            on_cancel=leave,
            on_add=add,
            on_choose_audio=choose_audio,
        )
    )
    screen.show(view())
    return Screen(
        screen.widget,
        frame=listening.frame,
        actions={"back": leave},
        close=listening.stop,
    )
