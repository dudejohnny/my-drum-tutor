from src.chart.derive import default_recipe, derive
from src.chart.model import Bar, RawNote, Section, Source
from src.store.model import LoadedSong, SongDetails


def quarter_song(*, bars=2, bpm=120.0, id="quarters"):
    notes = [
        RawNote(f"{tick}:{pitch}", tick, pitch, 90)
        for beat in range(bars * 4)
        for tick, pitch in [(beat * 960, 38 if beat % 2 else 36)]
    ]
    source = Source(
        title="Quarters",
        bpm=bpm,
        bars=[Bar(i, i * 3840, 3840, 4, 4) for i in range(bars)],
        raw_notes=notes,
        backing_notes=[],
        sections=[Section("Song", 0, bars - 1)],
        parts=[],
        part=None,
        stickings=[],
        warnings=[],
    )
    recipe = default_recipe(source)
    details = SongDetails(id=id, title="Quarters", recipe=recipe, bpm=bpm, bar_count=bars)
    return LoadedSong(details, source, derive(source, recipe), None)
