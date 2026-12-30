from functools import cache

import numpy as np

from src.audio.synth import band, finish, noise, sweep, times

HATS = {
    "hihat_closed": (0.08, 80),
    "hihat_open": (0.5, 8),
    "hihat_pedal": (0.06, 100),
    "crash": (1.3, 3),
    "ride": (0.8, 5),
}
TOMS = {"tom_1": 220, "tom_2": 165, "floor_tom": 110}


def metallic(t, seed):
    squares = sum(np.sign(np.sin(2 * np.pi * f * t)) for f in (205, 304, 370, 523, 540, 800))
    return squares.astype(np.float32) / 6 + 0.3 * noise(len(t), seed=seed)


def hat(rate, seconds, decay):
    t = times(seconds, rate)
    return band(metallic(t, 5), low=6000, high=16000, rate=rate) * np.exp(-t * decay)


def kick(rate):
    t = times(0.6, rate)
    return sweep(t, start=110, end=40, speed=18) * np.exp(-t * 6)


def snare(rate, tone=185):
    t = times(0.25, rate)
    skin = np.sin(2 * np.pi * tone * t) * np.exp(-t * 30)
    hiss = band(noise(len(t), seed=6), low=2000, high=12000, rate=rate) * np.exp(-t * 20)
    return (skin + hiss).astype(np.float32)


def click(rate):
    t = times(0.07, rate)
    return (np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 90)).astype(np.float32)


def bell(rate):
    t = times(0.6, rate)
    tones = np.sign(np.sin(2 * np.pi * 800 * t)) + np.sign(np.sin(2 * np.pi * 540 * t))
    return band(tones, low=500, high=5000, rate=rate) * np.exp(-t * 8)


def tom(rate, frequency):
    t = times(0.4, rate)
    return sweep(t, start=frequency * 1.6, end=frequency, speed=14) * np.exp(-t * 10)


def raw(drum, rate):
    if drum in HATS:
        return hat(rate, *HATS[drum])
    if drum in TOMS:
        return tom(rate, TOMS[drum])
    makers = {
        "kick": kick,
        "snare": snare,
        "snare_rim": lambda r: snare(r, 390),
        "cross_stick": click,
        "ride_bell": bell,
    }
    return makers[drum](rate)


@cache
def drum_pcm(drum_request):
    level = 0.45 if drum_request.drum in HATS else 0.9
    return finish(raw(drum_request.drum, drum_request.rate), drum_request.rate, peak=level)
