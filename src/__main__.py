import sys
from argparse import ArgumentParser

from PySide6.QtCore import QTimer

from src.app import AppSetup, application, open_app
from src.audio import output_device, output_silent
from src.plugs import PLUGS
from src.store.paths import places_from_environment

SMOKE_FRAMES = 10


def run_frames(qt_application, app):
    count = 0

    def step():
        nonlocal count
        app.tick(0.007)
        count += 1
        if count == SMOKE_FRAMES:
            qt_application.quit()

    timer = QTimer()
    timer.timeout.connect(step)
    timer.start(7)
    qt_application.exec()
    assert count >= SMOKE_FRAMES


def main():
    parser = ArgumentParser(prog="my-drum-tutor")
    parser.add_argument("--smoke", action="store_true", help="run 10 silent frames and exit")
    smoke = parser.parse_args().smoke
    open_output = output_silent.open_output if smoke else output_device.open_output
    places = places_from_environment()
    qt_application = application()
    app = open_app(AppSetup(places, open_output, output_silent.open_output, PLUGS))
    if smoke:
        run_frames(qt_application, app)
        app.close()
        return
    app.context.shell.start()
    status = qt_application.exec()
    app.close()
    sys.exit(status)


if __name__ == "__main__":
    main()
