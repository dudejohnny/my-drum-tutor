from dataclasses import make_dataclass
from functools import cache

import numpy as np

from src.audio.model import Pcm

Voicing = make_dataclass(
    "Voicing",
    ["harmonics", "attack", "decay", "sustain", "release", "detune"],
    frozen=True,
    slots=True,
)

NOTE_STYLES = {
    "piano": Voicing((1, 0.45, 0.2, 0.1), 0.004, 1.2, 0.0, 0.08, 0.0),
    "bell": Voicing((1, 0, 0.5, 0, 0.3), 0.002, 0.9, 0.0, 0.1, 0.002),
    "organ": Voicing((1, 0.6, 0.35, 0.25), 0.01, 4.0, 0.8, 0.05, 0.001),
    "guitar": Voicing((1, 0.55, 0.35, 0.2, 0.1), 0.003, 0.8, 0.0, 0.06, 0.0),
    "bass": Voicing((1, 0.5, 0.2), 0.006, 1.6, 0.2, 0.05, 0.0),
    "strings": Voicing((1, 0.5, 0.33, 0.25, 0.2), 0.08, 3.0, 0.7, 0.2, 0.004),
    "brass": Voicing((1, 0.7, 0.5, 0.35, 0.2), 0.03, 2.0, 0.6, 0.08, 0.001),
    "lead": Voicing((1, 0, 0.33, 0, 0.2), 0.008, 2.5, 0.6, 0.06, 0.002),
    "pad": Voicing((1, 0.3, 0.2), 0.15, 4.0, 0.8, 0.3, 0.005),
}
FAMILIES = [
    "piano",
    "bell",
    "organ",
    "guitar",
    "bass",
    "strings",
    "strings",
    "brass",
    "lead",
    "lead",
    "lead",
    "pad",
    "pad",
    "guitar",
    "bell",
    "bell",
]


def style_of(program):
    return NOTE_STYLES[FAMILIES[program // 8]]


def times(seconds, rate):
    return np.arange(round(seconds * rate), dtype=np.float32) / rate


def noise(length, *, seed):
    return np.random.default_rng(seed).uniform(-1, 1, length).astype(np.float32)


def band(signal, *, low, high, rate):
    spectrum = np.fft.rfft(signal)
    frequencies = np.fft.rfftfreq(len(signal), 1 / rate)
    keep = (frequencies / max(low, 1)) ** 4
    keep = keep / (1 + keep) / (1 + (frequencies / high) ** 4)
    return np.fft.irfft(spectrum * keep, len(signal)).astype(np.float32)


def sweep(t, *, start, end, speed):
    frequency = end + (start - end) * np.exp(-t * speed)
    rate = 1 / (t[1] - t[0])
    return np.sin(2 * np.pi * np.cumsum(frequency) / rate).astype(np.float32)


def finish(signal, rate, *, peak=0.9):
    signal = signal * (peak / max(float(np.abs(signal).max()), 1e-9))
    fade = min(len(signal), round(0.005 * rate))
    signal[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    stereo = np.repeat(signal.astype(np.float32)[:, None], 2, axis=1)
    stereo.flags.writeable = False
    return Pcm(stereo, rate)


@cache
def note_pcm(pitch, program, length, rate):
    voicing = style_of(program)
    t = times(length / 1000 + voicing.release, rate)
    frequency = 440 * 2 ** ((pitch - 69) / 12)
    signal = np.zeros_like(t)
    for number, weight in enumerate(voicing.harmonics, 1):
        if weight and frequency * number < rate / 2:
            signal += weight * np.sin(2 * np.pi * frequency * number * t)
            if voicing.detune:
                detuned = frequency * number * (1 + voicing.detune)
                signal += weight * 0.6 * np.sin(2 * np.pi * detuned * t)
    envelope = voicing.sustain + (1 - voicing.sustain) * np.exp(-t * 4 / voicing.decay)
    envelope *= np.minimum(1, t / voicing.attack)
    release_at = length / 1000
    envelope *= np.clip(1 - (t - release_at) / voicing.release, 0, 1)
    return finish(signal * envelope, rate, peak=0.35)
