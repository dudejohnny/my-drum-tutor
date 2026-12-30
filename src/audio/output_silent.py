import time
from dataclasses import make_dataclass
from threading import Event, Thread

from src.audio.model import FillRequest, OutputPort
from src.outcome import Outcome

SteppedPort = make_dataclass(
    "SteppedPort", ["port", "advance", "stall"], frozen=True, slots=True
)

BLOCK = 128
RATE = 48000


def open_output(output_request, fill):
    rate = output_request.rate or RATE
    stop = Event()

    def run():
        due = time.perf_counter()
        while not stop.is_set():
            fill(FillRequest(BLOCK * 4, due))
            due += BLOCK * 4 / rate
            stop.wait(max(0.0, due - time.perf_counter()))
            due = max(due, time.perf_counter() - 0.2)

    thread = Thread(target=run, name="silent output", daemon=True)
    thread.start()

    def close():
        stop.set()
        thread.join()

    return Outcome(OutputPort(rate, time.perf_counter, close))


def open_stepped(output_request, fill):
    rate = output_request.rate or RATE
    rendered = 0
    wanted = 0.0

    def now():
        return rendered / rate

    def advance(seconds):
        nonlocal rendered, wanted
        wanted += seconds * rate
        while rendered < round(wanted):
            frames = min(BLOCK, round(wanted) - rendered)
            fill(FillRequest(frames, rendered / rate))
            rendered += frames

    def stall(seconds):
        nonlocal rendered, wanted
        rendered += round(seconds * rate)
        wanted = rendered

    return SteppedPort(OutputPort(rate, now, lambda: None), advance, stall)
