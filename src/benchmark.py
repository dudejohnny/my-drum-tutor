import gc
import sys
import time
from dataclasses import make_dataclass
from itertools import pairwise

from src.audio import click_wood, output_device, output_silent
from src.audio.engine import EngineSetup, open_engine
from src.audio.model import (
    Buses,
    ClickRequest,
    OutputRequest,
    Play,
    SetBuses,
    Shot,
    Timeline,
)

Gaps = make_dataclass(
    "Gaps", ["callbacks", "typical_ms", "worst_ms", "device"], frozen=True, slots=True
)

SWITCH_INTERVAL = 0.0005


def clicks(rate):
    timeline = Timeline(0, 0, rate // 2, 0, True, 0)
    click = click_wood.click_pcm(ClickRequest(True, rate))
    return Play(timeline, None, [], [Shot(0, click, 1.0, "click")])


def measure_gaps(load):
    moments = []

    def timed(open_output):
        def opened(output_request, fill):
            def timed_fill(fill_request):
                moments.append(time.perf_counter())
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
    engine.send(SetBuses(Buses(0.0, 0.0, 0.0, 0.0)))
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
    return Gaps(len(gaps), gaps[len(gaps) // 2], gaps[-1], real_device)


def idle(rate):
    time.sleep(3)


def main():
    sys.setswitchinterval(SWITCH_INTERVAL)
    print(measure_gaps(idle))


if __name__ == "__main__":
    main()
