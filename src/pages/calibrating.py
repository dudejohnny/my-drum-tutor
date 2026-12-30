from dataclasses import make_dataclass, replace

from src.judging.calibration import median_offset
from src.judging.model import Windows
from src.outcome import Outcome
from src.session import free_play
from src.session.player import FreePlayerSetup, open_free_player

Calibrating = make_dataclass(
    "Calibrating",
    ["start", "stop", "frame", "running", "progress"],
    frozen=True,
    slots=True,
)

BPM = 100
BEAT_SECONDS = 60 / BPM
CLICKS = 12
SKIPPED = 4
WIDE = Windows(BEAT_SECONDS / 2, BEAT_SECONDS / 2)
TOO_FEW = "Too few hits. Play on every click and try again."


def calibration_of(judging):
    first = (SKIPPED - 0.5) * BEAT_SECONDS
    kept = [grade for grade in judging.grades if grade.target.at >= first]
    if len(kept) < (CLICKS - SKIPPED) / 2:
        return Outcome(None, TOO_FEW)
    return Outcome(median_offset(replace(judging, grades=kept)))


def make_calibrating(context, on_done):
    devices = context.devices
    player = None
    source = "midi"

    def stop():
        nonlocal player
        if player:
            player.close()
            player = None

    def start():
        nonlocal player
        stop()
        setup = free_play.FreeSetup(BPM, 4, 4, "quarters", WIDE, devices.engine.rate())
        player = open_free_player(
            FreePlayerSetup(
                engine=devices.engine,
                free_setup=setup,
                click_pcm=devices.click_pcm,
                audio_settings=lambda: replace(context.profile.audio(), metronome_on=True),
                calibration=lambda source: 0.0,
                save_free=lambda finished: None,
                save_time=lambda seconds: None,
                lost_device=lambda: None,
            )
        )
        player.play()

    def frame(tick):
        nonlocal source
        for stroke in tick.strokes:
            source = stroke.source
        current = player.frame(tick.strokes, elapsed=tick.elapsed)
        if current.run_at >= (CLICKS - 0.5) * BEAT_SECONDS:
            judging = current.judging
            stop()
            on_done(calibration_of(judging), source)

    def progress():
        current = player.state() if player else None
        if current is None or current.run_at < 0:
            return "Listen to the count-in…"
        number = min(CLICKS, int(current.run_at / BEAT_SECONDS) + 1)
        return f"Click {number} of {CLICKS}: play on every click"

    return Calibrating(start, stop, frame, lambda: player is not None, progress)
