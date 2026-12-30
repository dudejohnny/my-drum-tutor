from dataclasses import make_dataclass

from src.chart.model import BarRange

SuggestionInput = make_dataclass(
    "SuggestionInput",
    ["score", "bpm", "song_bpm", "weakest"],
    frozen=True,
    slots=True,
)
Suggestion = make_dataclass(
    "Suggestion",
    ["kind", "title", "detail", "bar_range", "bpm"],
    frozen=True,
    slots=True,
)

LOOP_BELOW = 85
RAISE_FROM = 90
TEMPO_STEP = 5


def suggest(suggestion_input):
    found = []
    weakest = suggestion_input.weakest
    if weakest and weakest.score < LOOP_BELOW:
        section = weakest.section
        bars = BarRange(section.first_bar, section.last_bar)
        found.append(
            Suggestion(
                "loop",
                f"Loop {section.name}",
                f"Bars {bars.first + 1}–{bars.last + 1} scored {int(weakest.score)}%",
                bars,
                None,
            )
        )
    bpm, song_bpm = suggestion_input.bpm, suggestion_input.song_bpm
    if suggestion_input.score >= RAISE_FROM and bpm < song_bpm:
        faster = min(round(song_bpm), round(bpm) + TEMPO_STEP)
        found.append(
            Suggestion("faster", f"Speed up to {faster} BPM", "You are ready", None, faster)
        )
    found.append(Suggestion("retry", "Retry", f"Play again at {round(bpm)} BPM", None, bpm))
    return found
