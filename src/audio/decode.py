from dataclasses import make_dataclass

import av
import numpy as np

from src.audio.model import Pcm
from src.outcome import Outcome

DecodeRequest = make_dataclass("DecodeRequest", ["path", "rate"], frozen=True, slots=True)

UNREADABLE = "This audio file cannot be read. Try an MP3, WAV, FLAC, M4A or OGG file."


def decoded_chunks(decode_request):
    with av.open(str(decode_request.path)) as container:
        resampler = av.AudioResampler(format="flt", layout="stereo", rate=decode_request.rate)
        for frame in container.decode(container.streams.audio[0]):
            yield from resampler.resample(frame)
        yield from resampler.resample(None)


def decode_audio(decode_request):
    try:
        chunks = [f.to_ndarray().reshape(-1, 2) for f in decoded_chunks(decode_request)]
    except (av.error.FFmpegError, OSError, IndexError, ValueError):
        return Outcome(None, UNREADABLE)
    if not chunks:
        return Outcome(None, UNREADABLE)
    samples = np.concatenate(chunks).astype(np.float32)
    samples.flags.writeable = False
    return Outcome(Pcm(samples, decode_request.rate))


def peaks(pcm, *, count):
    levels = np.abs(pcm.samples).max(axis=1)
    size = max(1, len(levels) // count)
    return [float(levels[i : i + size].max()) for i in range(0, len(levels), size)]
