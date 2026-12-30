from dataclasses import make_dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox

from src.ui.chart_view import ChartViewSetup, make_chart_view
from src.ui.kit_view import make_kit_row
from src.ui.meter import MeterData, make_meter
from src.ui.scale import fixed_width, scaled
from src.ui.song_map import make_song_map
from src.ui.summary import make_summary_bar
from src.ui.theme import color_of_score, color_of_state
from src.ui.widgets import (
    Choice,
    SegmentSetup,
    SliderSetup,
    ToggleSetup,
    box,
    button,
    clear,
    column,
    combo,
    keys_text,
    label,
    number,
    primary,
    row,
    segmented,
    slider,
    toggle,
)

PracticeSetup = make_dataclass(
    "PracticeSetup",
    [
        "theme",
        "header",
        "summary_setup",
        "on_play",
        "on_restart",
        "on_tempo",
        "on_bar",
        "on_note",
        "on_loop_toggle",
        "on_audio",
        "on_volume",
        "on_count_in",
        "on_loop_count_in",
        "on_mode",
        "on_strictness",
        "on_trainer",
        "on_edit",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
PracticeView = make_dataclass(
    "PracticeView",
    [
        "chart_data",
        "sections",
        "bar_count",
        "kit",
        "preferences",
        "audio",
        "song_bpm",
        "bpm_limits",
        "backing_label",
        ("fix_widget", object, None),
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
TrainerStatus = make_dataclass(
    "TrainerStatus",
    ["bpm", "step", "steps", "successes", "needed", "last_score", "done"],
    frozen=True,
    slots=True,
)
PracticeLive = make_dataclass(
    "PracticeLive",
    [
        "phase",
        "bpm",
        "mode",
        "marks",
        "song_map",
        "loop_text",
        "loop_on",
        "accuracy",
        "streak",
        "meter",
        "last_text",
        "count",
        "beat",
        "trainer",
        "status",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)
PracticeScreen = make_dataclass(
    "PracticeScreen",
    ["widget", "show", "update", "hit", "frame", "summary", "chart"],
    frozen=True,
    slots=True,
)
SwitchSetup = make_dataclass(
    "SwitchSetup", ["title", "name", "on", "texts", "hint"], frozen=True, slots=True
)
Part = make_dataclass("Part", ["content", "update"], frozen=True, slots=True)

RUNNING = {"count_in", "playing"}
MODES = [Choice("play", "Play"), Choice("wait", "Wait"), Choice("listen", "Listen")]
STRICTNESS = [
    Choice("relaxed", "Relaxed"),
    Choice("standard", "Standard"),
    Choice("strict", "Strict"),
]
COUNT_INS = [Choice(0, "None"), Choice(1, "1 bar"), Choice(2, "2 bars")]


def panel(title, *items):
    return column(label(title, role="caption"), *items, None, spacing=5)


def tempo_panel(practice_setup, practice_view):
    low, high = practice_view.bpm_limits.low, practice_view.bpm_limits.high
    song_bpm = practice_view.song_bpm
    value = label("", role="value")
    percent = label("", role="small")
    current = round(song_bpm)
    spin = number(SliderSetup(low, high, current, practice_setup.on_tempo))
    fixed_width(spin, 74)
    bar = slider(SliderSetup(low, high, current, practice_setup.on_tempo))
    fixed_width(bar, 150)
    down = button("−", lambda: practice_setup.on_tempo(spin.value() - 1))
    up = button("+", lambda: practice_setup.on_tempo(spin.value() + 1))
    reset = button("100%", lambda: practice_setup.on_tempo(song_bpm), tip=keys_text("Ctrl+0"))
    controls = [down, spin, up, bar, reset]
    layout = panel(
        "TEMPO",
        row(down, spin, up, value, spacing=6),
        row(bar, reset, percent, spacing=6),
    )

    def update(practice_live):
        shown = round(practice_live.bpm)
        value.setText("BPM")
        percent.setText(f"{practice_live.bpm / song_bpm:.0%}")
        for widget in (spin, bar):
            widget.blockSignals(True)
            widget.setValue(shown)
            widget.blockSignals(False)
        for widget in controls:
            widget.setEnabled(practice_live.phase not in RUNNING)

    return Part(layout, update)


def switch_panel(practice_setup, switch_setup):
    on, texts = switch_setup.on, switch_setup.texts
    text = label(texts[0] if on else texts[1], role="bold")

    def changed(checked):
        text.setText(texts[0] if checked else texts[1])
        practice_setup.on_audio(switch_setup.name, checked)

    switch = toggle(ToggleSetup(practice_setup.theme, on, changed))

    return panel(switch_setup.title, row(switch, text), label(switch_setup.hint, role="small"))


def control_bar(practice_setup, practice_view):
    theme = practice_setup.theme
    audio, preferences = practice_view.audio, practice_view.preferences
    restart = button("⏮", practice_setup.on_restart, role="round", tip="Restart (Home)")
    play = primary("▶", practice_setup.on_play, tip="Play or stop (Space)")
    play.setObjectName("round")
    play.setCheckable(True)
    tempo = tempo_panel(practice_setup, practice_view)

    loop_switch = toggle(ToggleSetup(theme, False, practice_setup.on_loop_toggle))
    loop_text = label("", role="bold")
    loop_hint = label("click first, then last bar", role="small")
    between = QCheckBox("count-in between passes")
    between.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    between.setChecked(preferences.loop_count_in)
    between.clicked.connect(practice_setup.on_loop_count_in)

    metronome = switch_panel(
        practice_setup,
        SwitchSetup("METRONOME", "metronome_on", audio.metronome_on, ["On", "Off"], ""),
    )
    dots = label("", role="small")
    metronome.insertWidget(2, dots)
    drums = switch_panel(
        practice_setup,
        SwitchSetup(
            "SONG DRUMS", "song_drums_on", audio.song_drums_on, ["On", "Muted"], "guide drums"
        ),
    )
    backing = switch_panel(
        practice_setup,
        SwitchSetup(
            "BACKING",
            "backing_on",
            audio.backing_on,
            ["On", "Off"],
            practice_view.backing_label,
        ),
    )
    volume = slider(
        SliderSetup(0, 100, round(audio.buses.backing * 100), practice_setup.on_volume)
    )
    fixed_width(volume, 90)
    backing.insertWidget(2, volume)

    count_in = combo(SegmentSetup(COUNT_INS, preferences.count_in, practice_setup.on_count_in))
    modes = segmented(SegmentSetup(MODES, "play", practice_setup.on_mode))
    strictness = combo(
        SegmentSetup(STRICTNESS, preferences.strictness, practice_setup.on_strictness)
    )
    trainer = button("Speed trainer…", practice_setup.on_trainer, tip=keys_text("Ctrl+T"))
    editing = practice_view.fix_widget is not None
    edit = button("Done editing" if editing else "Edit chart", practice_setup.on_edit)

    layout = row(
        row(restart, play, spacing=10),
        tempo.content,
        panel("LOOP", row(loop_switch, loop_text), loop_hint, between),
        metronome,
        drums,
        backing,
        panel("COUNT-IN", count_in, trainer),
        panel("MODE", modes, row(strictness, edit, None)),
        spacing=22,
        margins=12,
    )

    def update(practice_live):
        running = practice_live.phase in RUNNING
        play.setText("■" if running or practice_live.phase == "preparing" else "▶")
        play.setChecked(running)
        tempo.update(practice_live)
        loop_switch.setChecked(practice_live.loop_on)
        loop_text.setText(practice_live.loop_text)
        beat = practice_live.beat
        marks = ["●" if i + 1 == beat.number else "○" for i in range(beat.of)] if beat else []
        dots.setText(" ".join(marks))
        mode_buttons = modes.findChildren(type(restart))
        for choice, widget in zip(MODES, mode_buttons, strict=True):
            widget.setChecked(choice.value == practice_live.mode)
        for widget in [loop_switch, between, count_in, modes, strictness, trainer, edit]:
            widget.setEnabled(not running)

    return Part(box(layout, role="card"), update)


def stats_panel(theme):
    accuracy = label("—", role="big")
    streak = label("0", role="big")
    meter = make_meter(theme)
    last = label("", role="bold")
    trainer_bpm = label("", role="value")
    trainer_text = label("", role="small")
    trainer_box = box(row(trainer_bpm, trainer_text, None), role="bare")
    trainer_box.hide()
    status = label("", role="warning", wrap=True)
    layout = column(
        row(
            column(label("ACCURACY", role="caption"), accuracy, spacing=2),
            column(label("STREAK", role="caption"), streak, spacing=2),
            column(label("LAST HIT", role="caption"), last, meter.widget, spacing=2),
            spacing=24,
        ),
        trainer_box,
        status,
        margins=12,
    )

    def update(practice_live):
        score = practice_live.accuracy
        accuracy.setText("—" if score is None else f"{score:.0f}%")
        color = theme.note if score is None else color_of_score(theme, score)
        accuracy.setStyleSheet(f"color: {color};")
        streak.setText(str(practice_live.streak))
        meter.show(practice_live.meter)
        last.setText(practice_live.last_text)
        last.setStyleSheet(f"color: {practice_live.meter.color};")
        status.setText(practice_live.status)
        status.setVisible(bool(practice_live.status))
        trainer = practice_live.trainer
        trainer_box.setVisible(trainer is not None)
        if trainer:
            dots = "●" * trainer.successes + "○" * (trainer.needed - trainer.successes)
            last_pass = ""
            if trainer.last_score is not None:
                last_pass = f" · last pass {trainer.last_score:.0f}%"
            done = " · finished" if trainer.done else ""
            trainer_bpm.setText(f"{trainer.bpm:.0f} BPM")
            trainer_text.setText(
                f"step {trainer.step} of {trainer.steps} · {dots} "
                f"{trainer.successes} of {trainer.needed}{last_pass}{done}"
            )

    return Part(box(layout, role="card"), update)


def make_practice(practice_setup):
    theme = practice_setup.theme
    song_map = make_song_map(theme)
    chart = make_chart_view(
        ChartViewSetup(theme, practice_setup.on_bar, practice_setup.on_note)
    )
    count = label("", role="count")
    count.setParent(chart.widget)
    count.setAlignment(Qt.AlignmentFlag.AlignCenter)
    count.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    count.hide()
    kit = make_kit_row()
    stats = stats_panel(theme)
    bottom = box(
        row(stats.content, box(column(kit.widget, None, margins=12), role="card"), spacing=10)
    )
    bottom.layout().setStretch(1, 1)
    summary = make_summary_bar(practice_setup.summary_setup)
    controls_slot = column()
    fix_slot = column()
    body = column(
        row(label("SONG MAP", role="caption"), None),
        song_map.widget,
        chart.widget,
        controls_slot,
        bottom,
        fix_slot,
        summary.widget,
        spacing=8,
        margins=14,
    )
    body.setStretch(2, 1)
    widget = box(column(practice_setup.header.widget, body, spacing=0))
    controls = None
    shown = None
    editing = False

    def show(practice_view):
        nonlocal controls, shown, editing
        chart.show(practice_view.chart_data)
        kit.show(practice_view.kit)
        controls = control_bar(practice_setup, practice_view)
        while controls_slot.count():
            old = controls_slot.takeAt(0).widget()
            old.hide()
            old.deleteLater()
        controls_slot.addWidget(controls.content)
        clear(fix_slot)
        editing = practice_view.fix_widget is not None
        if editing:
            fix_slot.addWidget(practice_view.fix_widget)
        shown = None

    def update(practice_live):
        nonlocal shown
        if practice_live == shown:
            return
        chart.mark(practice_live.marks)
        song_map.show(practice_live.song_map)
        controls_keys = ("phase", "bpm", "mode", "loop_text", "loop_on", "beat")
        if shown is None or any(
            getattr(shown, k) != getattr(practice_live, k) for k in controls_keys
        ):
            controls.update(practice_live)
        stats.update(practice_live)
        count.setVisible(practice_live.count is not None)
        if practice_live.count is not None:
            count.setText(str(practice_live.count))
            count.setFixedSize(scaled(150), scaled(130))
            count.move(
                (chart.widget.width() - count.width()) // 2,
                (chart.widget.height() - count.height()) // 2,
            )
        finished = practice_live.phase == "finished"
        bottom.setVisible(not finished and not editing)
        if not finished:
            summary.hide()
        shown = practice_live

    def frame(elapsed):
        kit.frame(elapsed)

    return PracticeScreen(widget, show, update, kit.hit, frame, summary, chart)


def meter_data(theme, last, windows):
    color = color_of_state(theme, last.state) if last else theme.note
    offset = last.offset if last else None
    return MeterData(offset, windows.on_time, windows.late, color)
