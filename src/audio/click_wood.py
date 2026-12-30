from functools import cache

import numpy as np

from src.audio.synth import finish, times


@cache
def click_pcm(click_request):
    t = times(0.05, click_request.rate)
    pitch = 1600 if click_request.accented else 1100
    wood = np.sin(2 * np.pi * pitch * t) + 0.4 * np.sin(2 * np.pi * pitch * 2.7 * t)
    peak = 0.9 if click_request.accented else 0.6
    return finish(wood * np.exp(-t * 110), click_request.rate, peak=peak)
