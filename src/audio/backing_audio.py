import time
from functools import lru_cache

import numpy as np
from python_stretch import Signalsmith

from src.audio.backing_midi import chunked_int16
from src.audio.decode import DecodeRequest, decode_audio
from src.audio.model import Pcm
from src.outcome import Outcome

CHUNK_SECONDS = 0.1


@lru_cache(maxsize=1)
def decoded(decode_request):
    return decode_audio(decode_request)


def stretched(samples, *, speed, rate, should_stop):
    stretch = Signalsmith.Stretch()
    stretch.preset(2, rate)
    total = round(len(samples) / speed)
    out = np.zeros((total, 2), np.float32)
    step = round(CHUNK_SECONDS * rate * min(1.0, speed))
    for start in range(0, len(samples), step):
        if should_stop():
            return None
        block = samples[start : start + step]
        first = round(start / speed)
        wanted = round((start + len(block)) / speed) - first
        stretch.timeFactor = len(block) / wanted
        chunk = stretch.process(block.T.copy()).T
        count = max(0, min(len(chunk), total - first))
        out[first : first + count] = chunk[:count]
        time.sleep(0)
    return out


def render(backing_request, *, should_stop=bool):
    rate = backing_request.rate
    outcome = decoded(DecodeRequest(backing_request.audio_path, rate))
    if outcome.problem:
        return outcome
    samples = outcome.value.samples
    speed = backing_request.bpm / backing_request.song_bpm
    if abs(speed - 1) > 1e-9:
        samples = stretched(samples, speed=speed, rate=rate, should_stop=should_stop)
        if samples is None:
            return Outcome(None)
    return Outcome(Pcm(chunked_int16(samples, rate=rate), rate))
