from collections import deque
from dataclasses import make_dataclass
from queue import SimpleQueue

from src.audio.mixer import drain, halt, mix, mix_state
from src.audio.model import Reading

EngineSetup = make_dataclass(
    "EngineSetup",
    ["open_output", "open_fallback", "output_request"],
    frozen=True,
    slots=True,
)
Engine = make_dataclass(
    "Engine",
    [
        "send",
        "readings",
        "segments",
        "rate",
        "now",
        "switch",
        "close",
        "last_callback",
        "problem",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)

HISTORY = 4096


def open_engine(engine_setup):
    commands = SimpleQueue()
    readings = deque(maxlen=HISTORY)
    segments = deque(maxlen=HISTORY)
    state = mix_state(rate=48000, commands=commands, segments=segments)
    port = None
    problem = None
    called_at = 0.0

    def fill(fill_request):
        nonlocal called_at
        readings.append(Reading(state.frame, fill_request.moment))
        called_at = state_now()
        return mix(state, fill_request.frames)

    def state_now():
        return port.now() if port else 0.0

    def switch(output_request):
        nonlocal port, problem, called_at
        if port:
            port.close()
            port = None
        drain(state)
        halt(state)
        outcome = engine_setup.open_output(output_request, fill)
        problem = outcome.problem
        opened = outcome.value or engine_setup.open_fallback(output_request, fill).value
        state.rate = opened.rate
        port = opened
        called_at = port.now()
        return outcome

    def close():
        if port:
            port.close()

    switch(engine_setup.output_request)
    return Engine(
        send=commands.put,
        readings=readings,
        segments=segments,
        rate=lambda: state.rate,
        now=state_now,
        switch=switch,
        close=close,
        last_callback=lambda: called_at,
        problem=lambda: problem,
    )
