from dataclasses import replace

from src.audio.decode import DecodeRequest, decode_audio, peaks
from src.chart.timing import seconds_at
from src.context import Route
from src.pages.common import PlayRequest, player_for
from src.session.model import PracticeOptions
from src.store import songs
from src.store.model import NewSong
from src.ui.align import AlignSetup, AlignView, make_align
from src.ui.dialogs import PathRequest, ask_open_path
from src.ui.widgets import Screen

AUDIO_PATTERN = "Audio files (*.mp3 *.wav *.flac *.m4a *.ogg)"
PEAKS_PER_SECOND = 200


def open_page(context, song_id):
    library = context.places.library
    song_ref = songs.SongRef(library, song_id)

    def abandon(problem):
        context.shell.toast(problem)
        context.go(Route("catalog"))
        return context.shell.screen()

    outcome = songs.load_song(song_ref)
    if outcome.problem:
        return abandon(outcome.problem)
    loaded = outcome.value
    if loaded.audio_path is None:
        path = ask_open_path(PathRequest(context.shell.window, "Audio file", AUDIO_PATTERN, ""))
        if not path:
            return abandon("This song has no audio file to align.")
        attached = songs.attach_audio(library, NewSong(loaded.details, None, path))
        if attached.problem:
            return abandon(attached.problem)
        loaded = songs.load_song(song_ref).value
    decoded = decode_audio(DecodeRequest(loaded.audio_path, context.devices.engine.rate()))
    if decoded.problem:
        return abandon(decoded.problem)
    pcm = decoded.value
    seconds = len(pcm.samples) / pcm.rate
    levels = peaks(pcm, count=max(1, round(seconds * PEAKS_PER_SECOND)))
    per_second = len(levels) / seconds
    chart, details = loaded.chart, loaded.details
    bar_seconds = [seconds_at(bar.start, chart.bpm) for bar in chart.bars]
    player = None
    playhead = None

    def view():
        offset = details.audio_offset
        return AlignView(
            levels,
            per_second,
            offset,
            [offset + time for time in bar_seconds],
            seconds,
            playhead,
            player is not None,
        )

    def set_offset(offset):
        nonlocal details
        offset = round(min(max(offset, 0.0), seconds), 4)
        details = replace(details, audio_offset=offset)
        songs.save_details(library, details)
        if player:
            player.set_details(details)
        screen.show(view())

    def stop():
        nonlocal player, playhead
        if player:
            player.close()
        player, playhead = None, None

    def all_on():
        return replace(
            context.profile.audio(), metronome_on=True, song_drums_on=True, backing_on=True
        )

    def toggle():
        nonlocal player
        if player:
            stop()
        else:
            options = PracticeOptions(chart, context.devices.engine.rate())
            request = PlayRequest(
                replace(loaded, details=details),
                options,
                lambda run: None,
                lambda time: None,
                all_on,
            )
            player = player_for(context, request)
            player.set_mode("listen")
            player.play()
        screen.show(view())

    def frame(tick):
        nonlocal playhead
        if player is None:
            return
        player_state = player.frame(tick.strokes, elapsed=tick.elapsed)
        if player_state.practice.phase == "finished":
            stop()
        else:
            song_seconds = seconds_at(max(0.0, player_state.place.tick), chart.bpm)
            playhead = details.audio_offset + song_seconds
        screen.show(view())

    def done():
        context.go(Route("catalog"))

    made = make_align(
        AlignSetup(
            context.theme(), details.title, loaded.audio_path.name, set_offset, toggle, done
        )
    )
    screen = Screen(
        made.widget, made.show, frame=frame, actions={"play": toggle, "back": done}, close=stop
    )
    screen.show(view())
    return screen
