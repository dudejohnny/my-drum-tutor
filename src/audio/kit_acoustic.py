from functools import cache

import numpy as np

from src.audio.synth import band, finish, noise, sweep, times

CYMBALS = {
    "hihat_closed": (0.12, 60, 7000, 14000, 0.45),
    "hihat_open": (0.7, 6, 6000, 14000, 0.45),
    "hihat_pedal": (0.09, 70, 4000, 10000, 0.4),
    "crash": (1.6, 2.6, 3000, 13000, 0.7),
    "ride": (1.2, 3.5, 4500, 9000, 0.45),
}
TOMS = {"tom_1": (210, 150), "tom_2": (170, 118), "floor_tom": (120, 80)}


def kick(rate):
    t = times(0.4, rate)
    body = sweep(t, start=150, end=48, speed=30) * np.exp(-t * 11)
    beater = band(noise(len(t), seed=1), low=1000, high=4000, rate=rate) * np.exp(-t * 200)
    return body + 0.5 * beater


def snare(rate, *, seed=2, snap=1.0):
    t = times(0.3, rate)
    skin = sweep(t, start=240, end=180, speed=40) * np.exp(-t * 22)
    wires = band(noise(len(t), seed=seed), low=1500, high=9000, rate=rate)
    return 0.7 * skin + snap * wires * np.exp(-t * 18)


def rim_shot(rate):
    signal = snare(rate, seed=3, snap=0.8)
    t = times(0.3, rate)
    return signal + 0.9 * np.sin(2 * np.pi * 800 * t) * np.exp(-t * 35)


def cross_stick(rate):
    t = times(0.12, rate)
    wood = np.sin(2 * np.pi * 1700 * t) + 0.6 * np.sin(2 * np.pi * 420 * t)
    return (wood * np.exp(-t * 70)).astype(np.float32)


def tom(rate, start, end):
    t = times(0.45, rate)
    skin = band(noise(len(t), seed=4), low=200, high=2000, rate=rate) * np.exp(-t * 30)
    return sweep(t, start=start, end=end, speed=12) * np.exp(-t * 9) + 0.3 * skin


def cymbal(rate, seconds, decay, low, high, level):
    t = times(seconds, rate)
    wash = band(noise(len(t), seed=int(low)), low=low, high=high, rate=rate)
    partials = sum(np.sin(2 * np.pi * f * t) for f in (3140, 4210, 5370, 6810))
    return level * (wash + 0.06 * partials) * np.exp(-t * decay)


def bell(rate):
    t = times(0.9, rate)
    tones = sum(w * np.sin(2 * np.pi * f * t) for f, w in [(880, 1), (2210, 0.7), (3520, 0.5)])
    return (tones * np.exp(-t * 6)).astype(np.float32)


def raw(drum, rate):
    if drum in CYMBALS:
        return cymbal(rate, *CYMBALS[drum])
    if drum in TOMS:
        return tom(rate, *TOMS[drum])
    makers = {
        "kick": kick,
        "snare": snare,
        "snare_rim": rim_shot,
        "cross_stick": cross_stick,
        "ride_bell": bell,
    }
    return makers[drum](rate)


@cache
def drum_pcm(drum_request):
    level = CYMBALS[drum_request.drum][4] if drum_request.drum in CYMBALS else 0.9
    return finish(raw(drum_request.drum, drum_request.rate), drum_request.rate, peak=level)
