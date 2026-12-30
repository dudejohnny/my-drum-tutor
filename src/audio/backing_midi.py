import time

import numpy as np

from src.audio.model import Pcm
from src.audio.synth import note_pcm
from src.chart.timing import seconds_at
from src.outcome import Outcome

LENGTH_STEP = 20
TAIL_SECONDS = 1.0


def chunked_int16(samples, *, rate):
    size = rate // 10
    out = np.zeros(samples.shape, np.int16)
    for start in range(0, len(samples), size):
        block = np.clip(samples[start : start + size], -1, 1)
        out[start : start + size] = block * 32767
        time.sleep(0)
    out.flags.writeable = False
    return out


def render(backing_request, *, should_stop=bool):
    rate, bpm = backing_request.rate, backing_request.bpm
    seconds = seconds_at(backing_request.length, bpm) + TAIL_SECONDS
    buffer = np.zeros((round(seconds * rate), 2), np.float32)
    for note in backing_request.backing_notes:
        if should_stop():
            return Outcome(None)
        length = seconds_at(note.length, bpm) * 1000
        length = max(LENGTH_STEP, round(length / LENGTH_STEP) * LENGTH_STEP)
        samples = note_pcm(note.pitch, note.program, length, rate).samples
        start = round(seconds_at(note.tick, bpm) * rate)
        count = max(0, min(len(samples), len(buffer) - start))
        buffer[start : start + count] += samples[:count] * (note.velocity / 127)
        time.sleep(0)
    return Outcome(Pcm(chunked_int16(buffer, rate=rate), rate))
