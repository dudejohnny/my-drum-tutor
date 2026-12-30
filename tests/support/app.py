import time
from dataclasses import make_dataclass

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QAbstractButton, QApplication

from src.app import AppSetup, application, open_app
from src.audio import output_silent
from src.outcome import Outcome
from src.plugs import PLUGS
from src.store.paths import places_from_environment

Harness = make_dataclass(
    "Harness",
    ["app", "context", "ports", "run", "until", "screen", "press", "shot", "close"],
    frozen=True,
    slots=True,
)

STEP = 0.01


def open_harness():
    qt_application = application()
    ports = []

    def open_output(output_request, fill):
        ports.append(output_silent.open_stepped(output_request, fill))
        return Outcome(ports[-1].port)

    app = open_app(AppSetup(places_from_environment(), open_output, open_output, PLUGS))
    window = app.context.shell.window
    window.resize(1440, 900)
    qt_application.processEvents()

    def step(seconds=STEP):
        ports[-1].advance(seconds)
        app.tick(seconds)
        qt_application.processEvents()

    def run(seconds):
        for _ in range(round(seconds / STEP)):
            step()

    def until(done, *, limit=60.0):
        for _ in range(round(limit / STEP)):
            if done():
                return
            step()
            time.sleep(0.0002)
        assert done()

    def screen():
        return app.context.shell.screen()

    def press(text, *, nth=0):
        qt_application.processEvents()
        buttons = screen().widget.findChildren(QAbstractButton)
        shown = [b for b in buttons if b.isVisible() and b.text().startswith(text)]
        assert shown, [b.text() for b in buttons]
        shown[nth].click()
        qt_application.processEvents()

    def shot(path):
        for _ in range(3):
            QApplication.processEvents()
        window.grab().save(str(path))

    def close():
        app.close()
        qt_application.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        qt_application.processEvents()

    return Harness(app, app.context, ports, run, until, screen, press, shot, close)
