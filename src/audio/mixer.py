from dataclasses import make_dataclass, replace
from queue import Empty

import numpy as np

from src.audio.model import Buses, Halt, Play, Segment, SetBuses, Shift, Strike
from src.audio.schedule import shots_in_order

MAX_VOICES = 48
FADE_IN = 0.002
FADE_OUT = 0.010
INT16 = 1 / 32768

Voice = make_dataclass(
    "Voice",
    ["samples", "position", "gain", "bus", "delay", "fade_left", "scheduled"],
    slots=True,
)
MixState = make_dataclass(
    "MixState",
    [
        "rate",
        "commands",
        "segments",
        "frame",
        "rolling",
        "run_frame",
        "play",
        "shots",
        "next_shot",
        "voices",
        "buses",
        "fade_from",
    ],
    slots=True,
)


def mix_state(*, rate, commands, segments):
    return MixState(rate, commands, segments, 0, False, 0, None, iter(()), None, [], Buses(), 0)


def add_voice(state, voice):
    state.voices.append(voice)
    del state.voices[:-MAX_VOICES]


def voice_of(samples, *, gain, bus, delay=0, fade_left=None, scheduled=False):
    return Voice(samples, 0, gain, bus, delay, fade_left, scheduled)


def backing_slice(state, frames):
    play = state.play
    if play is None or play.backing is None:
        return None
    timeline, samples = play.timeline, play.backing.pcm.samples
    base = play.backing.origin + timeline.range_start
    fade_in, fade_out = FADE_IN * state.rate, FADE_OUT * state.rate
    run = state.run_frame + np.arange(frames)
    started = run >= timeline.start
    period = timeline.length + timeline.gap
    inside = run % period if timeline.loops else run
    out = np.zeros((frames, 2), np.float32)

    def add(mask, index, gain):
        mask = mask & (index >= 0) & (index < len(samples))
        if mask.any():
            out[mask] += samples[index[mask]] * (INT16 * gain[mask])[:, None]

    body = started & (inside >= 0) & (inside < timeline.length)
    rising = np.minimum(inside, run - state.fade_from) + 1
    add(body, base + inside, np.clip(rising / fade_in, 0, 1).astype(np.float32))
    after = (run - timeline.length) % period if timeline.loops else run - timeline.length
    tail = started & (run >= timeline.length) & (after >= 0) & (after < fade_out)
    tail = tail & (run - after > timeline.start)
    add(tail, base + timeline.length + after, (1 - after / fade_out).astype(np.float32))
    return out


def ramp(length):
    return np.linspace(1, 0, length, dtype=np.float32)[:, None]


def release_backing(state, seconds):
    frames = round(seconds * state.rate)
    samples = backing_slice(state, frames)
    if samples is not None:
        add_voice(state, voice_of(samples * ramp(frames), gain=1.0, bus="backing"))


def start_play(state, play):
    timeline = play.timeline
    state.play = play
    state.rolling = True
    state.run_frame = timeline.start - timeline.lead
    state.fade_from = timeline.start
    state.shots = shots_in_order(play)
    state.next_shot = next(state.shots, None)
    state.segments.append(Segment(state.frame, state.run_frame, True))


def halt(state):
    if not state.rolling:
        return
    release_backing(state, FADE_OUT)
    fade = round(FADE_OUT * state.rate)
    for voice in state.voices:
        if voice.scheduled and voice.fade_left is None:
            voice.fade_left = fade
    state.rolling = False
    state.play = None
    state.next_shot = None
    state.shots = iter(())
    state.segments.append(Segment(state.frame, state.run_frame, False))


def apply(state, command):
    match command:
        case Play():
            halt(state)
            start_play(state, command)
        case Halt():
            halt(state)
        case Strike():
            add_voice(state, voice_of(command.pcm.samples, gain=command.gain, bus="hits"))
        case SetBuses():
            state.buses = command.buses
        case Shift() if state.play and state.play.backing:
            release_backing(state, FADE_IN)
            backing = replace(state.play.backing, origin=command.origin)
            state.play = replace(state.play, backing=backing)
            state.fade_from = state.run_frame


def drain(state):
    while True:
        try:
            apply(state, state.commands.get_nowait())
        except Empty:
            return


def take_shots(state, frames):
    while state.next_shot and state.next_shot.frame < state.run_frame + frames:
        shot = state.next_shot
        delay = max(0, shot.frame - state.run_frame)
        add_voice(
            state,
            voice_of(
                shot.pcm.samples, gain=shot.gain, bus=shot.bus, delay=delay, scheduled=True
            ),
        )
        state.next_shot = next(state.shots, None)


def mix_voice(state, voice, out):
    start = voice.delay
    count = min(len(out) - start, len(voice.samples) - voice.position)
    if voice.fade_left is not None:
        count = min(count, voice.fade_left)
    block = voice.samples[voice.position : voice.position + count]
    block = block * (voice.gain * getattr(state.buses, voice.bus))
    if voice.fade_left is not None:
        total = round(FADE_OUT * state.rate)
        levels = (voice.fade_left - np.arange(count, dtype=np.float32)) / total
        block = block * levels[:, None]
        voice.fade_left -= count
    out[start : start + count] += block
    voice.position += count
    voice.delay = 0
    return voice.position < len(voice.samples) and voice.fade_left != 0


def mix(state, frames):
    drain(state)
    out = np.zeros((frames, 2), np.float32)
    if state.rolling:
        backing = backing_slice(state, frames)
        if backing is not None:
            out += backing * state.buses.backing
        take_shots(state, frames)
    state.voices = [voice for voice in state.voices if mix_voice(state, voice, out)]
    np.clip(out, -1, 1, out)
    state.frame += frames
    if state.rolling:
        state.run_frame += frames
    return out
