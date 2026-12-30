from src.context import Route
from src.inputs.model import Stroke
from src.store import history
from tests.support.play import shows


def test_hits_are_graded_against_the_grid_and_the_session_is_saved(harness):
    harness.context.go(Route("free"))
    harness.press("▶")
    engine = harness.context.devices.engine
    harness.until(lambda: engine.segments and engine.segments[-1].rolling)
    segment = engine.segments[-1]
    moments = [
        (segment.frame - segment.run_frame) / engine.rate() + beat * 60 / 90 + 0.005
        for beat in range(8)
    ]

    def done():
        while moments and moments[0] <= engine.now():
            stroke = Stroke("midi", "snare", 90, moments.pop(0))
            harness.context.devices.strokes.append(stroke)
        return not moments

    harness.until(done, limit=60)
    harness.run(0.3)
    assert shows(harness, "100%")
    assert shows(harness, "of 8 hits")
    harness.press("■")
    profile = harness.context.profile
    [session] = history.free_sessions(profile.database, profile.user())
    assert (session.hit_count, session.bpm, session.meter) == (8, 90, "4/4")
    assert session.on_time_share == 1.0
    assert abs(session.mean_offset - 0.005) < 0.004


def test_tempo_meter_and_grid_change_only_while_stopped(harness):
    harness.context.go(Route("free"))
    harness.press("+")
    harness.press("6/8")
    harness.press("Triplets")
    assert shows(harness, "91")
    assert shows(harness, "nearest triplet note")
    harness.press("▶")
    harness.screen().actions["tempo_up"]()
    assert shows(harness, "91")
