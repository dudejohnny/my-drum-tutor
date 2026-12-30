from dataclasses import make_dataclass

from src.chart.drums import DRUM_BY_NAME
from src.chart.timing import bar_at, beats
from src.judging.model import STRICTNESS
from src.judging.score import BarInput, accuracy, bar_scores, summarise
from src.session import practice
from src.session.model import CountBeat
from src.session.plan import place_at
from src.stats.bests import best_by_tempo
from src.ui.chart_view import ChartMarks, ExtraMark, Shadow
from src.ui.practice import PracticeLive, TrainerStatus, meter_data
from src.ui.song_map import SongMapData
from src.ui.summary import SummaryView
from src.ui.theme import color_of_score
from src.ui.widgets import offset_text

LiveInput = make_dataclass(
    "LiveInput",
    ["theme", "chart", "player_state", "selecting", "first_bar", "wrong_hits"],
    frozen=True,
    slots=True,
    kw_only=True,
)
WrongHit = make_dataclass("WrongHit", ["tick", "drum", "age"], frozen=True, slots=True)
SummaryInput = make_dataclass("SummaryInput", ["practice", "new_best"], frozen=True, slots=True)

SHADOW_SECONDS = 1.0
RUNNING = practice.RUNNING
STATE_WORDS = {"soft": "too soft", "loud": "too loud", "extra": "not in the chart"}


def best_text(run_records, strictness):
    found = best_by_tempo(run_records, strictness)
    if not found:
        return ""
    best = max(found, key=lambda t: (t.score, t.bpm))
    return f"Best {best.score:.0f}% at {best.bpm:.0f} BPM"


def last_text(last):
    if last is None:
        return "—"
    name = DRUM_BY_NAME[last.drum].label
    if last.state == "extra":
        return f"{name} not in the chart"
    if last.offset is None:
        return f"{name} missed" if last.state == "missed" else f"{name} hit"
    word = STATE_WORDS.get(last.state)
    return f"{name} {offset_text(last.offset)}" + (f", {word}" if word else "")


def playhead_of(player_state):
    if player_state.practice.phase == "finished":
        return None
    return player_state.place.tick


def marks_of(live_input):
    player_state = live_input.player_state
    current = player_state.practice
    judging, run_plan = current.judging, current.run_plan
    states, extras, drawn = {}, [], []
    if judging:
        pass_index = player_state.place.pass_index
        states = {
            g.target.note_id: g.state
            for g in judging.grades
            if g.target.pass_index == pass_index and g.state != "waiting"
        }
        if run_plan.mode != "wait":
            extras = [
                ExtraMark(place_at(run_plan, max(e.at, 0.0)).tick, e.drum)
                for e in judging.extras
                if e.pass_index == pass_index
            ]
        drawn = [
            Shadow(hit.tick, hit.drum, 1 - hit.age / SHADOW_SECONDS)
            for hit in live_input.wrong_hits
        ]
    loop = current.loop
    label = ""
    if loop:
        label = "LOOP"
        if current.phase in RUNNING:
            label = f"LOOP · pass {player_state.place.pass_index + 1}"
    return ChartMarks(
        states=states,
        extras=extras,
        shadows=drawn,
        playhead=playhead_of(player_state),
        loop=loop,
        loop_label=label,
        selected=live_input.first_bar,
    )


def map_data(live_input):
    current, chart = live_input.player_state.practice, live_input.chart
    colors = {}
    if current.judging:
        bar_input = BarInput(current.judging, chart.notes, chart.bars)
        colors = {
            b.bar_index: color_of_score(live_input.theme, b.score)
            for b in bar_scores(bar_input)
        }
    tick = playhead_of(live_input.player_state)
    return SongMapData(
        len(chart.bars),
        chart.sections,
        colors,
        current.loop,
        None if tick is None else bar_at(chart.bars, tick).index,
    )


def beat_of(live_input):
    tick = live_input.player_state.place.tick
    starts = list(beats(bar_at(live_input.chart.bars, int(tick))))
    return CountBeat(sum(start <= tick for start in starts), len(starts))


def status_text(live_input):
    current = live_input.player_state.practice
    message = current.message or live_input.player_state.problem
    if message:
        return message
    if current.phase == "paused":
        return "Paused. Space resumes after a count-in."
    if current.phase == "preparing":
        return "Preparing the backing…"
    if live_input.selecting:
        end = "first" if live_input.first_bar is None else "last"
        return f"Click the {end} bar of the loop."
    if current.passes and current.run_plan and current.run_plan.loops:
        best = max(p.score for p in current.passes)
        return f"Last pass {current.passes[-1].score:.0f}% · best pass {best:.0f}%"
    return ""


def trainer_status(current):
    state = current.trainer
    if state is None:
        return None
    return TrainerStatus(
        current.bpm,
        state.step_index + 1,
        len(state.tempos),
        state.successes,
        state.setup.needed,
        state.last_score,
        state.done,
    )


def live_view(live_input):
    player_state = live_input.player_state
    current = player_state.practice
    judging = current.judging
    windows = STRICTNESS[current.options.strictness]
    last = judging.last if judging else None
    count = player_state.count_beat.number if player_state.count_beat else None
    loop = current.loop
    return PracticeLive(
        phase=current.phase,
        bpm=current.bpm,
        mode=current.mode,
        marks=marks_of(live_input),
        song_map=map_data(live_input),
        loop_text=f"Bars {loop.first + 1} – {loop.last + 1}" if loop else "Off",
        loop_on=loop is not None or live_input.selecting,
        accuracy=accuracy(judging) if judging else None,
        streak=judging.streak if judging else 0,
        meter=meter_data(live_input.theme, last, windows),
        last_text=last_text(last),
        count=count,
        beat=beat_of(live_input) if current.phase in RUNNING else None,
        trainer=trainer_status(current),
        status=status_text(live_input),
    )


def summary_view(summary_input):
    current = summary_input.practice
    chart = current.options.chart
    judging = current.judging
    summary = summarise(judging)
    scores = bar_scores(BarInput(judging, chart.notes, chart.bars))
    worst = min(scores, key=lambda b: b.score, default=None)
    saved = practice.saved_run(current)
    mode = {"play": "RUN COMPLETE", "wait": "WAIT MODE", "listen": "LISTEN"}
    climbed = current.trainer and current.trainer.done
    title = "TRAINER COMPLETE" if climbed else mode[current.run_plan.mode]
    heading = (
        f"{title} · {current.bpm:.0f} BPM "
        f"({current.bpm / chart.bpm:.0%}) · {current.options.strictness.title()}"
    )
    note = "" if saved else "Not saved to history."
    return SummaryView(
        heading,
        summary,
        saved and summary_input.new_best,
        current.bpm,
        note,
        worst.bar_index if worst and worst.score < 100 else None,
        saved,
    )
