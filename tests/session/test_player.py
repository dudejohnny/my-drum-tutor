import time

import pytest

from src.audio import backing_none, click_wood, kit_acoustic, output_silent
from src.audio.engine import EngineSetup, open_engine
from src.audio.model import OutputRequest
from src.audio.worker import open_worker
from src.inputs.model import Stroke
from src.judging.model import STRICTNESS
from src.outcome import Outcome
from src.session.free_play import FreeSetup, stats_of
from src.session.model import PracticeOptions
from src.session.player import (
    FreePlayerSetup,
    PlayerSetup,
    open_free_player,
    open_player,
)
from src.store.model import AudioSettings
from tests.support.songs import quarter_song

STEP = 0.005


def stepped_engine():
    ports = []

    def open_output(output_request, fill):
        ports.append(output_silent.open_stepped(output_request, fill))
        return Outcome(ports[-1].port)

    engine = open_engine(EngineSetup(open_output, open_output, OutputRequest(None, None)))
    return engine, ports[0].advance


def moments_for(engine, seconds):
    segment = engine.segments[-1]
    frame = segment.frame + seconds * engine.rate() - segment.run_frame
    return frame / engine.rate()


def script(engine, advance, player, *, offset, limit=12.0, calibration=0.0):
    hit = set()
    state = player.state()
    for _ in range(int(limit / STEP)):
        advance(STEP)
        strokes = []
        judging = state.practice.judging
        if judging and state.practice.phase in ("count_in", "playing") and offset is not None:
            for grade in judging.grades:
                target = grade.target
                key = target.note_id, target.pass_index
                if key not in hit and engine.segments and engine.segments[-1].rolling:
                    moment = moments_for(engine, target.at + offset + calibration)
                    if moment <= engine.now():
                        hit.add(key)
                        strokes.append(Stroke("midi", target.drum, 90, moment))
        state = player.frame(strokes, elapsed=STEP)
        if state.practice.phase == "preparing":
            time.sleep(0.001)
        if state.practice.phase == "finished":
            break
    return state


def open_test_player(engine, saved, *, calibration=0.0):
    worker = open_worker()
    loaded = quarter_song()
    setup = PlayerSetup(
        engine=engine,
        worker=worker,
        loaded_song=loaded,
        practice_options=PracticeOptions(loaded.chart, engine.rate()),
        render=backing_none.render,
        drum_pcm=kit_acoustic.drum_pcm,
        click_pcm=click_wood.click_pcm,
        audio_settings=AudioSettings,
        calibration=lambda source: calibration,
        level_of=lambda stroke: None,
        save_run=saved.append,
        save_time=lambda seconds: None,
        lost_device=lambda: None,
    )
    return open_player(setup), worker


@pytest.mark.parametrize(
    ("offset", "score", "stars"), [(0.0, 100, 3), (0.06, 50, 0), (None, 0, 0)]
)
def test_scripted_players_on_the_stepped_output(offset, score, stars):
    engine, advance = stepped_engine()
    saved = []
    player, worker = open_test_player(engine, saved)
    player.play()
    state = script(engine, advance, player, offset=offset)
    worker.close()
    assert state.practice.phase == "finished"
    assert state.practice.passes[0].score == score
    [done] = saved
    if offset == 0.06:
        assert all(g.offset == pytest.approx(0.06, abs=0.002) for g in done.judging.grades)
    assert sum(score >= limit for limit in (60, 80, 95)) == stars


def test_calibration_is_taken_off_every_hit():
    engine, advance = stepped_engine()
    saved = []
    player, worker = open_test_player(engine, saved, calibration=0.08)
    player.play()
    state = script(engine, advance, player, offset=0.0, calibration=0.08)
    worker.close()
    assert state.practice.passes[0].score == 100


def test_count_in_beats_pause_and_resume_through_the_player():
    engine, advance = stepped_engine()
    player, worker = open_test_player(engine, [])
    player.play()
    beats = set()
    for _ in range(700):
        advance(STEP)
        state = player.frame([], elapsed=STEP)
        if state.count_beat:
            beats.add(state.count_beat.number)
        if state.practice.phase == "preparing":
            time.sleep(0.001)
    assert beats == {1, 2, 3, 4} and state.practice.phase == "playing"
    player.play()
    advance(STEP)
    assert player.frame([], elapsed=STEP).practice.phase == "paused"
    assert not engine.segments[-1].rolling
    player.play()
    advance(STEP)
    state = player.frame([], elapsed=STEP)
    assert state.practice.phase == "count_in" and state.run_at < state.practice.start_at
    player.restart()
    assert player.state().practice.phase == "preparing"
    player.close()
    worker.close()


def test_free_play_through_the_player():
    engine, advance = stepped_engine()
    saved = []
    free_setup = FreeSetup(100.0, 4, 4, "quarters", STRICTNESS["standard"], engine.rate())
    player = open_free_player(
        FreePlayerSetup(
            engine=engine,
            free_setup=free_setup,
            click_pcm=click_wood.click_pcm,
            audio_settings=AudioSettings,
            calibration=lambda source: 0.0,
            save_free=saved.append,
            save_time=lambda seconds: None,
            lost_device=lambda: None,
        )
    )
    player.play()
    beat = 0
    for _ in range(1200):
        advance(STEP)
        strokes = []
        if engine.segments:
            moment = moments_for(engine, beat * 0.6 + 0.01)
            if moment <= engine.now():
                strokes.append(Stroke("keyboard", "snare", None, moment))
                beat += 1
        state = player.frame(strokes, elapsed=STEP)
    player.stop()
    stats = stats_of(saved[0])
    assert stats.hit_count == beat and stats.on_time_share == 1.0
    assert stats.mean_offset == pytest.approx(0.01, abs=0.002)
    assert state.run_at > 3
