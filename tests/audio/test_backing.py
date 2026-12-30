import time
import wave
from threading import Event

import av
import numpy as np
import pytest

from src.audio import backing_audio, backing_midi, backing_none
from src.audio.decode import UNREADABLE, DecodeRequest, decode_audio, peaks
from src.audio.model import BackingRequest
from src.audio.worker import Job, open_worker
from src.chart.model import BackingNote

RATE = 48000
CLICKS = [RATE // 2 + i * RATE // 2 for i in range(38)]


def click_track():
    samples = np.zeros(RATE * 20, np.float32)
    n = np.arange(400)
    for at in CLICKS:
        samples[at : at + 400] = np.sin(2 * np.pi * 1500 * n / RATE) * np.exp(-n / 80)
    return samples


@pytest.fixture(scope="module")
def click_wav(tmp_path_factory):
    path = tmp_path_factory.mktemp("audio") / "clicks.wav"
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((click_track() * 30000).astype(np.int16).tobytes())
    return path


def request(**changes):
    values = {
        "song_id": "s",
        "bpm": 120.0,
        "song_bpm": 120.0,
        "rate": RATE,
        "backing_notes": [],
        "audio_path": None,
        "length": 0,
    }
    return BackingRequest(**(values | changes))


def onset(samples, expected):
    low = max(0, expected - 2400)
    window = np.abs(samples[low : expected + 2400, 0].astype(np.float32))
    return low + int(np.argmax(window > 0.3 * window.max()))


@pytest.mark.parametrize(
    ("speed", "tolerance"), [(0.25, 15), (0.5, 5), (0.8, 5), (1.0, 5), (1.2, 5), (2.0, 5)]
)
def test_stretched_audio_keeps_note_positions(click_wav, speed, tolerance):
    made = backing_audio.render(request(bpm=120 * speed, audio_path=click_wav)).value
    assert len(made.samples) == round(RATE * 20 / speed)
    checked = CLICKS if speed > 0.4 else CLICKS[:8]
    errors = [abs(onset(made.samples, round(at / speed)) - round(at / speed)) for at in checked]
    assert max(errors) <= tolerance * RATE / 1000


def test_midi_backing_places_notes_at_their_ticks():
    notes = [BackingNote(960, 960, 60, 100, 0, 0)]
    made = backing_midi.render(request(backing_notes=notes, bpm=60.0, length=3840)).value
    assert made.samples.dtype == np.int16 and len(made.samples) == RATE * 5
    sounding = np.flatnonzero(made.samples[:, 0])
    assert RATE <= sounding[0] < RATE + 100


def test_no_backing_renders_nothing():
    outcome = backing_none.render(request())
    assert outcome.value is None and outcome.problem is None


def encoded_mp3(path):
    with av.open(str(path), "w") as container:
        stream = container.add_stream("libmp3lame", rate=RATE)
        samples = (click_track()[:RATE] * 30000).astype(np.int16)[None, :]
        frame = av.AudioFrame.from_ndarray(samples.copy(), format="s16", layout="mono")
        frame.sample_rate = RATE
        for packet in [*stream.encode(frame), *stream.encode(None)]:
            container.mux(packet)


def test_decodes_mp3_to_stereo_at_the_engine_rate(tmp_path):
    path = tmp_path / "a.mp3"
    encoded_mp3(path)
    pcm = decode_audio(DecodeRequest(path, 44100)).value
    assert pcm.rate == 44100 and pcm.samples.shape[1] == 2
    assert len(pcm.samples) == pytest.approx(44100, abs=4000)
    assert max(peaks(pcm, count=100)) > 0.5


def test_an_unreadable_audio_file_is_a_plain_problem(tmp_path):
    path = tmp_path / "bad.mp3"
    path.write_bytes(b"not audio")
    assert decode_audio(DecodeRequest(path, RATE)).problem == UNREADABLE
    assert backing_audio.render(request(audio_path=path)).problem == UNREADABLE


def results_of(worker, count):
    found = []
    until = time.monotonic() + 5
    while len(found) < count and time.monotonic() < until:
        found += worker.results()
        time.sleep(0.005)
    return found


def test_the_worker_keeps_only_the_newest_job_of_a_kind():
    worker = open_worker()
    release, started = Event(), Event()

    def blocking(should_stop):
        started.set()
        release.wait()
        return "first"

    worker.submit(Job("other", 0, blocking))
    started.wait()
    for number in (1, 2, 3):
        worker.submit(Job("render", number, lambda should_stop, n=number: n))
    release.set()
    found = results_of(worker, 2)
    worker.close()
    assert [(r.kind, r.id, r.value) for r in found] == [
        ("other", 0, "first"),
        ("render", 3, 3),
    ]
