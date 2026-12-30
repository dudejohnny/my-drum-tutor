from PySide6.QtWidgets import QApplication, QLabel, QWidget

from src.chart.timing import seconds_at
from src.context import PracticeRoute, Route
from src.inputs.model import Stroke
from src.store import songs

VELOCITIES = {"ghost": 30, "normal": 80, "accent": 120}


def chart_view(harness):
    found = harness.screen().widget.findChildren(QWidget)
    return next(w.chart_view for w in found if hasattr(w, "chart_view"))


def shows(harness, text):
    QApplication.processEvents()
    labels = harness.screen().widget.findChildren(QLabel)
    return any(label.isVisible() and text in label.text() for label in labels)


def load_chart(harness, song_id):
    song_ref = songs.SongRef(harness.context.places.library, song_id)
    return songs.load_song(song_ref).value.chart


def new_segment(harness, before):
    segments = harness.context.devices.engine.segments
    return bool(segments) and segments[-1] is not before and segments[-1].rolling


def play_notes(harness, chart, *, bpm, offset, until, drum=None):
    engine = harness.context.devices.engine
    before = engine.segments[-1] if engine.segments else None
    harness.until(lambda: new_segment(harness, before))
    segment = engine.segments[-1]
    waiting = []
    if offset is not None:
        for note in chart.notes:
            seconds = seconds_at(note.tick, bpm) + offset
            moment = (segment.frame + seconds * engine.rate() - segment.run_frame) / (
                engine.rate()
            )
            waiting.append(Stroke("midi", note.drum, VELOCITIES[note.level], moment))
    waiting.sort(key=lambda stroke: stroke.moment)

    def done():
        while waiting and waiting[0].moment <= engine.now():
            harness.context.devices.strokes.append(waiting.pop(0))
        return until()

    harness.until(done, limit=200)


def scripted_run(harness, song_id, *, offset):
    chart = load_chart(harness, song_id)
    harness.context.go(Route("practice", PracticeRoute(song_id, autoplay=True)))
    play_notes(
        harness,
        chart,
        bpm=chart.bpm,
        offset=offset,
        until=lambda: shows(harness, "RUN COMPLETE"),
    )


def toast_text(harness):
    labels = harness.context.shell.window.findChildren(QLabel, "toast")
    return labels[0].text()
