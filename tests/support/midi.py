from io import BytesIO

import mido

COWBELL = 56


def demo_midi():
    midi = mido.MidiFile(ticks_per_beat=480)
    track = mido.MidiTrack()
    midi.tracks.append(track)
    track.append(mido.MetaMessage("track_name", name="Demo Groove", time=0))
    track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(100), time=0))
    timed = []
    for bar in range(4):
        start = bar * 1920
        for i in range(8):
            timed.append((start + i * 240, 42, 80))
        timed += [(start, 36, 100), (start + 480, 38, 110), (start + 1440, 38, 30)]
        timed.append((start + 960, COWBELL, 90))
    events = [
        (tick + offset, kind, pitch, velocity)
        for tick, pitch, velocity in timed
        for offset, kind in [(0, "note_on"), (60, "note_off")]
    ]
    previous = 0
    for tick, kind, pitch, velocity in sorted(events):
        step = tick - previous
        message = mido.Message(kind, channel=9, note=pitch, velocity=velocity, time=step)
        track.append(message)
        previous = tick
    out = BytesIO()
    midi.save(file=out)
    return out.getvalue()
