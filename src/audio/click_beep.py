from functools import cache

import numpy as np

from src.audio.synth import finish, times


@cache
def click_pcm(click_request):
    t = times(0.06, click_request.rate)
    pitch = 1760 if click_request.accented else 880
    envelope = np.minimum(1, t / 0.002) * np.exp(-t * 60)
    peak = 0.8 if click_request.accented else 0.55
    return finish(np.sin(2 * np.pi * pitch * t) * envelope, click_request.rate, peak=peak)
