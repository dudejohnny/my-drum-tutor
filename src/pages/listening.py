from dataclasses import make_dataclass

from src.pages.common import PlayRequest, player_for
from src.session.model import PracticeOptions
from src.store.model import LoadedSong

Listening = make_dataclass("Listening", ["toggle", "frame", "stop"], frozen=True, slots=True)


def make_listening(context, on_playhead):
    player = None

    def stop():
        nonlocal player
        if player:
            player.close()
            player = None
            on_playhead(None)

    def toggle(draft):
        nonlocal player
        if player:
            stop()
            return
        chart = draft.chart
        audio_path = draft.audio_source if draft.details.backing_kind == "audio" else None
        loaded = LoadedSong(draft.details, draft.source, chart, audio_path)
        options = PracticeOptions(chart, context.devices.engine.rate())
        request = PlayRequest(loaded, options, lambda run: None, lambda seconds: None)
        player = player_for(context, request)
        player.set_mode("listen")
        player.play()

    def frame(tick):
        if player is None:
            return
        player_state = player.frame(tick.strokes, elapsed=tick.elapsed)
        if player_state.practice.phase == "finished":
            stop()
        else:
            on_playhead(max(0.0, player_state.place.tick))

    return Listening(toggle, frame, stop)
