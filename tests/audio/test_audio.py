import numpy as np
import pytest

from src.audio import (
    click_beep,
    click_wood,
    kit_acoustic,
    kit_electronic,
    output_silent,
)
from src.audio.clock import ClockLine, ClockView, adapt, run_seconds
from src.audio.engine import EngineSetup, open_engine
from src.audio.model import (
    Backing,
    Buses,
    ClickRequest,
    DrumRequest,
    Halt,
    OutputRequest,
    Pcm,
    Play,
    Reading,
    Segment,
    SetBuses,
    Shift,
    Shot,
    Strike,
    Timeline,
)
from src.chart.drums import DRUMS
from src.outcome import Outcome

RATE = 1000


def recorder():
    blocks = []
    stepped = []

    def open_output(output_request, fill):
        def recording(fill_request):
            out = fill(fill_request)
            blocks.append(out.copy())
            return out

        port = output_silent.open_stepped(output_request, recording)
        stepped.append(port)
        return Outcome(port.port)

    engine = open_engine(EngineSetup(open_output, open_output, OutputRequest(None, RATE)))
    engine.send(SetBuses(Buses(1.0, 1.0, 1.0, 1.0)))

    def render(seconds):
        start = len(blocks)
        stepped[-1].advance(seconds)
        return np.concatenate(blocks[start:])[:, 0]

    return engine, render


def pcm(values):
    samples = np.repeat(np.asarray(values, np.float32)[:, None], 2, axis=1)
    return Pcm(samples, RATE)


def ramp_backing(frames):
    samples = np.repeat(np.arange(frames, dtype=np.int16)[:, None], 2, axis=1)
    return Pcm(samples, RATE)


def value(index):
    return index / 32768


def play(*, start=0, lead=0, length=1000, gap=0, loops=False, range_start=0, **rest):
    timeline = Timeline(start, lead, length, gap, loops, range_start)
    backing = rest.get("backing")
    return Play(timeline, backing, rest.get("lead_shots", []), rest.get("shots", []))


def test_shots_start_at_their_exact_sample_after_the_count_in():
    engine, render = recorder()
    lead = [Shot(-500, pcm([0.5]), 1.0, "click")]
    shots = [Shot(0, pcm([0.25]), 1.0, "drums"), Shot(333, pcm([0.75]), 1.0, "drums")]
    engine.send(play(lead=500, lead_shots=lead, shots=shots))
    out = render(1.0)
    assert np.flatnonzero(out).tolist() == [0, 500, 833]
    assert out[[0, 500, 833]].tolist() == [0.5, 0.25, 0.75]


def test_loop_seam_keeps_time_and_crossfades():
    engine, render = recorder()
    shots = [Shot(10, pcm([0.5]), 1.0, "drums")]
    engine.send(
        play(length=300, loops=True, backing=Backing(ramp_backing(400), 0), shots=shots)
    )
    out = render(0.9)
    for start in (0, 300, 600):
        assert out[start + 10] == pytest.approx(0.5 + value(10))
        assert out[start + 100] == pytest.approx(value(100))
    assert out[300] == pytest.approx(value(300) + value(0) * 0.5)
    assert out[305] == pytest.approx(value(5) + value(305) * 0.5)


def test_range_start_origin_and_resume_never_play_the_bar_before():
    engine, render = recorder()
    backing = Backing(ramp_backing(2000), 100)
    engine.send(play(start=200, lead=50, range_start=300, length=500, backing=backing))
    out = render(0.6)
    assert not out[:50].any()
    assert out[60] == pytest.approx(value(100 + 300 + 210))
    assert not out[360:].any()


def test_a_count_in_gap_is_silent_between_passes():
    engine, render = recorder()
    shots = [Shot(150, pcm([0.5]), 1.0, "click")]
    engine.send(
        play(
            length=100,
            gap=100,
            loops=True,
            backing=Backing(ramp_backing(1000), 0),
            shots=shots,
        )
    )
    out = render(0.4)
    assert np.flatnonzero(out[120:200]).tolist() == [30]
    assert out[250] == pytest.approx(value(50))


def test_halt_fades_and_publishes_a_stopped_segment_while_strikes_ring_on():
    engine, render = recorder()
    engine.send(play(backing=Backing(ramp_backing(1000), 500)))
    render(0.1)
    engine.send(Halt())
    engine.send(Strike(pcm([0.0] * 30 + [0.5]), 1.0))
    out = render(0.1)
    assert out[0] == pytest.approx(value(600), rel=0.01)
    assert not out[10:30].any() and out[30] == pytest.approx(0.5)
    assert [s.rolling for s in engine.segments] == [True, False]
    assert engine.segments[-1].run_frame == 100


def test_shift_moves_the_backing_at_once():
    engine, render = recorder()
    engine.send(play(backing=Backing(ramp_backing(2000), 0)))
    render(0.1)
    engine.send(Shift(400))
    assert render(0.1)[50] == pytest.approx(value(550))


def test_at_most_48_voices_and_output_is_clipped():
    engine, render = recorder()
    for _ in range(60):
        engine.send(Strike(pcm([0.5] * 10), 1.0))
    assert render(0.02)[0] == 1.0


def test_switching_output_keeps_the_frame_counter():
    engine, render = recorder()
    render(0.1)
    engine.switch(OutputRequest("other", RATE))
    engine.send(SetBuses(Buses()))
    render(0.1)
    assert [r.frame for r in engine.readings][-1] >= 100
    assert engine.rate() == RATE and engine.problem() is None


def test_an_output_that_cannot_open_falls_back():
    def broken(output_request, fill):
        return Outcome(None, "no device")

    def silent(output_request, fill):
        return Outcome(output_silent.open_stepped(output_request, fill).port)

    engine = open_engine(EngineSetup(broken, silent, OutputRequest(None, RATE)))
    assert engine.problem() == "no device" and engine.rate() == RATE


def test_clock_follows_drift_and_re_anchors_after_a_dropout():
    line = ClockLine(0, 10.0, RATE)
    for step in range(1, 400):
        line = adapt(line, Reading(step * 100, 10.0 + step * 0.1001))
    predicted = line.moment + (40000 - line.frame) / RATE
    assert predicted == pytest.approx(10.0 + 400 * 0.1001, abs=0.006)
    jumped = adapt(line, Reading(40000, 99.0))
    assert (jumped.frame, jumped.moment) == (40000, 99.0)


def test_a_hit_is_placed_by_the_segment_active_when_it_was_played():
    segments = [Segment(100, -50, True), Segment(1100, 950, False), Segment(2000, 800, True)]
    view = ClockView(ClockLine(0, 0.0, RATE), segments)
    assert run_seconds(view, 0.6) == pytest.approx(0.45)
    assert run_seconds(view, 1.5) == pytest.approx(0.95)
    assert run_seconds(view, 2.1) == pytest.approx(0.9)


@pytest.mark.parametrize("kit", [kit_acoustic, kit_electronic])
def test_each_kit_has_a_distinct_sound_for_every_drum(kit):
    sounds = [kit.drum_pcm(DrumRequest(drum.name, 48000)).samples for drum in DRUMS]
    for samples in sounds:
        assert samples.dtype == np.float32 and samples.shape[1] == 2
        assert 0.2 < np.abs(samples).max() <= 0.91 and not samples.flags.writeable
    assert len({samples[:2000].tobytes() for samples in sounds}) == len(DRUMS)


@pytest.mark.parametrize("click", [click_wood, click_beep])
def test_clicks_accent_the_first_beat(click):
    accented = click.click_pcm(ClickRequest(True, 48000)).samples
    plain = click.click_pcm(ClickRequest(False, 48000)).samples
    assert np.abs(accented).max() > np.abs(plain).max()
