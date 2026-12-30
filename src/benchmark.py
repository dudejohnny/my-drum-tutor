import gc
import os
import sys
import time
import wave
from dataclasses import make_dataclass
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PySide6.QtWidgets import QApplication

from src.app import AppSetup, application, open_app
from src.audio import (
    backing_audio,
    backing_midi,
    click_wood,
    output_device,
    output_silent,
)
from src.audio.engine import EngineSetup, open_engine
from src.audio.model import (
    BackingRequest,
    Buses,
    ClickRequest,
    OutputRequest,
    Play,
    SetBuses,
    Shot,
    Timeline,
)
from src.chart.model import BackingNote
from src.content.build import PIECES, build
from src.context import PracticeRoute, Route
from src.plugs import PLUGS
from src.store.paths import HOME_VARIABLE, places_from_environment

Gaps = make_dataclass(
    "Gaps",
    ["callbacks", "typical_ms", "worst_ms", "output_delay_ms", "device"],
    frozen=True,
    slots=True,
)
Frames = make_dataclass(
    "Frames",
    ["frames", "typical_ms", "slow_ms", "worst_ms", "size"],
    frozen=True,
    slots=True,
)

SWITCH_INTERVAL = 0.0005


def clicks(rate):
    timeline = Timeline(0, 0, rate // 2, 0, True, 0)
    click = click_wood.click_pcm(ClickRequest(True, rate))
    return Play(timeline, None, [], [Shot(0, click, 1.0, "click")])


def measure_gaps(load):
    moments = []
    delays = []

    def timed(open_output):
        def opened(output_request, fill):
            def timed_fill(fill_request):
                moments.append(time.perf_counter())
                delays.append((fill_request.moment - moments[-1]) * 1000)
                return fill(fill_request)

            return open_output(output_request, timed_fill)

        return opened

    engine = open_engine(
        EngineSetup(
            timed(output_device.open_output),
            timed(output_silent.open_output),
            OutputRequest(None, None),
        )
    )
    real_device = engine.problem() is None
    engine.send(SetBuses(Buses(0.0, 0.0, 0.0, 0.0, 0.0)))
    engine.send(clicks(engine.rate()))
    time.sleep(0.3)
    gc.disable()
    first = len(moments)
    load(engine.rate())
    measured = moments[first:]
    gc.enable()
    engine.close()
    gaps = sorted((after - before) * 1000 for before, after in pairwise(measured))
    assert gaps
    delay = sorted(delays)[len(delays) // 2]
    return Gaps(len(gaps), gaps[len(gaps) // 2], gaps[-1], delay, real_device)


def idle(rate):
    time.sleep(3)


def write_song_audio(path, *, seconds):
    rng = np.random.default_rng(0)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(44100)
        for _ in range(seconds):
            f.writeframes(rng.integers(-8000, 8000, 88200, np.int16).tobytes())


def render_load(rate):
    notes = [BackingNote(i * 240, 480, 40 + i % 24, 90, (i % 3) * 32, 1) for i in range(1600)]
    with TemporaryDirectory() as folder:
        path = Path(folder, "song.wav")
        write_song_audio(path, seconds=240)
        request = BackingRequest(
            song_id="benchmark",
            bpm=96.0,
            song_bpm=120.0,
            rate=rate,
            backing_notes=notes,
            audio_path=path,
            length=1600 * 240,
        )
        for module in (backing_midi, backing_audio):
            started = time.perf_counter()
            module.render(request)
            print(f"{module.__name__}: {time.perf_counter() - started:.1f} s")


def seconds_of(action):
    started = time.perf_counter()
    action()
    return time.perf_counter() - started


def silent_app():
    places = places_from_environment()
    silent = output_silent.open_output
    return open_app(AppSetup(places, silent, silent, PLUGS))


def measure_frames(app, size):
    window = app.context.shell.window
    window.resize(*size)
    app.context.go(Route("practice", PracticeRoute("beat01", autoplay=True)))
    durations = []
    before = started = time.perf_counter()
    while before - started < 8:
        time.sleep(0.007)
        now = time.perf_counter()
        app.tick(now - before)
        QApplication.processEvents()
        durations.append((time.perf_counter() - now) * 1000)
        before = now
    app.context.go(Route("catalog"))
    ordered = sorted(durations[len(durations) // 2 :])
    return Frames(
        len(ordered),
        ordered[len(ordered) // 2],
        ordered[len(ordered) * 99 // 100],
        ordered[-1],
        f"{size[0]}x{size[1]}",
    )


def measure_app():
    qt_application = application()
    apps = []
    for name in ("first start", "later start"):
        seconds = seconds_of(lambda: apps.append(silent_app()))
        qt_application.processEvents()
        print(f"{name}: {seconds:.2f} s")
        if name == "first start":
            apps.pop().close()
    [app] = apps
    song = build(PIECES[-1])

    def open_song():
        app.context.go(Route("practice", PracticeRoute(PIECES[-1].id)))
        qt_application.processEvents()

    print(f"open the longest song: {seconds_of(open_song):.2f} s")
    with TemporaryDirectory() as folder:
        path = Path(folder, "song.mid")
        path.write_bytes(song.data)

        def import_song():
            app.context.go(Route("drop", [path]))
            qt_application.processEvents()

        print(f"import preview of a MIDI file: {seconds_of(import_song):.2f} s")
    for size in [(1440, 900), (1920, 1080)]:
        print(measure_frames(app, size))
    app.close()


def main():
    sys.setswitchinterval(SWITCH_INTERVAL)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    with TemporaryDirectory() as folder:
        os.environ[HOME_VARIABLE] = folder
        measure_app()
    print("idle", measure_gaps(idle))
    print("rendering", measure_gaps(render_load))


if __name__ == "__main__":
    main()
