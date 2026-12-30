# My Drum Tutor: low-level design

How to build what [hld.md](hld.md) describes. The order of work is in [workplan.md](workplan.md).
All code follows [code-style.md](../code-style.md): `make_dataclass`, frozen and slotted, no
comments or docstrings, parameters named after their dataclass, `assert` for programming errors.

Notation here: `Name(a, b)` is a frozen dataclass with those fields. `f(x) -> Y` is a function.
Fields with defaults use `make_dataclass("Thresholds", ["name", ("ghost_max", int, 40)], …)`, with
`field(default_factory=list)` for lists.

One shape is used everywhere something outside our control can fail: `Outcome(value, problem)` in
`outcome.py`. Exactly one is set, except where noted; `problem` is a sentence for the user.

## 1. Files

```
src/
  __main__.py            main(): picks the audio output, opens the app, runs Qt
  app.py                 composition root: library, profile, devices, window, navigation
  plugs.py               the one table of alternatives (notation, kit, click, backing)
  context.py             what a screen gets: Context, Route, Memory
  devices.py             engine, worker, keyboard, MIDI, sounds, loss of a device
  profile.py             the current user and the stored settings
  startup.py             open the library, install the built-in pieces
  outcome.py             Outcome
  benchmark.py           start-up, frame times and callback gaps under load
  pages/                 one controller per screen, PAGES maps a route name to open_page;
                         settings/ one controller per settings page
  chart/     drums.py model.py timing.py midi_reader.py derive.py ornaments.py checks.py midi_writer.py
  notation/  shapes.py rhythm.py layout.py glyphs.py full.py heads.py
  judging/   model.py matching.py timed.py listening.py waiting.py grid.py score.py trainer.py calibration.py
  stats/     bests.py weak_spots.py calendar.py suggestions.py
  audio/     model.py mixer.py engine.py clock.py schedule.py output_device.py output_silent.py
             synth.py kit_acoustic.py kit_electronic.py click_wood.py click_beep.py
             decode.py backing_midi.py backing_audio.py backing_none.py worker.py
  inputs/    model.py mapping.py presets.py keyboard.py midi_device.py
  store/     model.py codec.py paths.py database.py settings.py users.py history.py songs.py archive.py
  content/   patterns.py beats.py rudiments.py songs.py build.py
  session/   model.py plan.py practice.py player.py free_play.py
  ui/        theme.py scale.py widgets.py plots.py painter.py chart_view.py song_map.py kit_view.py shell.py
             catalog.py practice.py summary.py trainer_setup.py results.py free_play.py
             import_preview.py align.py history.py statistics.py song_editor.py settings/*.py
             header.py meter.py waveform.py workbench.py chart_fixes.py chart_preview.py
             song_form.py free_grid.py dialogs.py
tests/       same folders, and support/ with the stepped app harness
```

**Import rule**, enforced by a test that reads the imports:

- `chart`, `notation`, `judging`, `stats`, `inputs/{model,mapping,presets}.py`, `store/model.py`,
  `audio/model.py`, `session/{model,plan,practice}.py` import only the standard library, each other
  and `outcome.py`; `chart` readers and writers also `mido`. None of them imports numpy or Qt.
- `store/model.py` holds every stored record, so `stats`, `session` and `ui` can use the records
  without touching the store. `ui` never imports other `store` files, `sounddevice` or `rtmidi2`.
- Only `plugs.py` imports the alternatives of a plug point. One exception: `practice.py` holds
  `JUDGES = {"play": timed, "listen": listening, "wait": waiting}`, since that is session logic.

## 2. chart

### Drums (`drums.py`)

`Drum(name, label, step, head, key)`. `DRUMS` is a list; `DRUM_BY_NAME` a dict.
`step` counts half spaces up from the bottom staff line.

| name | label | step | head | default key |
| --- | --- | --- | --- | --- |
| kick | Kick | 1 | round | B |
| snare | Snare | 5 | round | F |
| snare_rim | Rim shot | 5 | slashed | G |
| cross_stick | Cross-stick | 5 | cross | V |
| hihat_closed | Hi-hat | 9 | cross | J |
| hihat_open | Open hi-hat | 9 | circled | K |
| hihat_pedal | Hi-hat pedal | -1 | cross | N |
| tom_1 | Tom 1 | 7 | round | D |
| tom_2 | Tom 2 | 6 | round | S |
| floor_tom | Floor tom | 3 | round | A |
| crash | Crash | 10 | cross | L |
| ride | Ride | 8 | cross | H |
| ride_bell | Ride bell | 8 | diamond | ; |

`CHART_PITCHES` maps General MIDI pitch to drum for song files: 35 36 kick; 38 40 snare; 37
cross_stick; 42 hihat_closed; 46 hihat_open; 44 hihat_pedal; 48 50 tom_1; 45 47 tom_2; 41 43
floor_tom; 49 crash; 51 59 ride; 53 ride_bell. `NEAREST` suggests a drum for the rest: 57 52 55
crash; others none. `PITCH_NAMES` names every General MIDI percussion pitch (35 to 81).

### Model (`model.py`)

```
TICKS = 960
Bar(index, start, length, numerator, denominator)          ticks
Section(name, first_bar, last_bar)                          bar indexes, inclusive
RawNote(id, tick, pitch, velocity)                          id is "<file tick>:<pitch>"
BackingNote(tick, length, pitch, velocity, program, channel)
Part(track, channel, name, note_count)
Source(title, bpm, bars, raw_notes, backing_notes, sections, parts, part, stickings, warnings)
ReadRequest(data, part)                                     part None means detect
Thresholds(ghost_max, accent_min, enabled)                  defaults 40, 105, True
Fix(note_id, action, value)                                 action: delete drum level sticking plain
Recipe(mapping, thresholds, sections, fixes)                mapping: dict pitch -> drum name or None
Note(id, tick, drum, level, sticking, ornament, span)       level: ghost normal accent
                                                            ornament: none flam drag roll; span in ticks
Chart(bpm, bars, notes, sections, has_dynamics)
UnmappedPitch(pitch, name, count, suggestion)
Check(bar_index, text, fixes)                               fixes: list of Fix, may be empty
BarRange(first, last)
```

`stickings` is a list of `Sticking(note_id, hand)`, read from the file and never edited; user changes
are fixes. `mapping` is a dynamic dict. The user's sections live in `Recipe.sections`, which starts as
a copy of the file's; `Chart.sections` always comes from the recipe.

`level_for(thresholds, velocity)` gives ghost, normal or accent. It serves both the song thresholds
and the kit ranges, which are also a `Thresholds`.

### Timing (`timing.py`)

`seconds_at(tick, bpm)`, `tick_at(seconds, bpm)`, `bar_at(bars, tick)` (bisect),
`beats(bar) -> [tick]`: the clicks of a bar. A beat is a quarter for `/4`, a half for `/2`, a dotted
quarter for 6/8 9/8 12/8, otherwise an eighth. `beam_groups(bar)` equals the beats, except 5/8 is
3+2, 7/8 is 2+2+3 (eighths), and `/2` meters use quarters. `bpm` always means quarter notes per minute.

### Reading (`midi_reader.py`)

`read_midi(read_request) -> Outcome(source)`. Parse with `mido.MidiFile(file=BytesIO(data),
clip=True)`; without `clip` one bad byte rejects the file. This is a boundary to untrusted input:
catch `OSError, EOFError, ValueError, KeyError, IndexError, TypeError, mido.KeySignatureError` once
around the parse. Problems, in plain words: not a MIDI file; format 2 is not supported; no notes at
all; no drum notes.

1. Merge tracks with absolute file ticks. Rescale with `round(tick * 960 / ticks_per_beat)`.
   Ids use the **file** tick. Drop exact duplicates of tick and pitch, keeping the louder.
2. Parts are (track, channel) pairs with notes. Detection: channel 10 (index 9) with most notes;
   else a track whose name contains drum, perc, kit or beat; else both fields of the outcome are
   set: a `Source` with `part=None`, no raw notes and `parts` filled, and the problem "This file has
   no drum notes. Choose the drum part yourself."
3. All notes of every other part become backing notes, except channel index 9, which is never
   played as a pitched instrument. Programs come from the latest program
   change on the channel. Notes with no note-off end at the next note of that pitch or song end.
4. The first `set_tempo` gives `bpm` (default 120), rounded to 2 decimals. A later different tempo
   adds the warning "The tempo changes at bar N. This song may not play correctly."
5. Bars from time signatures (default 4/4) up to the last note-off of any part, rounded up to a whole bar. A
   signature change inside a bar takes effect at the next bar line. More than 999 bars: problem.
6. Markers become sections, each up to the bar before the next. No markers: one section "Song".
7. Text events of the form `sticking <pitch> <R|L>` in the drum track become `stickings`. This is
   how the starter content carries them.

### Deriving (`derive.py`)

`derive(source, recipe) -> Chart`, in order: map pitches (dropping None and unmapped), set levels
by thresholds, recognise ornaments, apply stickings, apply fixes in list order. Fix `plain` turns
an ornament into a plain note and gives its grace notes back. When two notes land on the same tick
and drum, keep the louder. Also `default_recipe(source)`, `unmapped(source, recipe)`,
`drums_found(chart)`, `add_fix(recipe, fix)`, `undo_fix(recipe, fix)`.

`ornaments.py`: `recognise(ornament_input) -> [Note]`, per drum over consecutive notes. A **grace gap**
is at most 45 ms at the song tempo *and* under 100 ticks, so written 32nds are never graces. On snare
and toms only, a run of 2, 3 or 4 notes whose gaps are all grace gaps is a flam, drag, drag; the last
note is the main one and keeps its tick, and `span` reaches back to the first grace. Any other run
of 4 or more notes with gaps under 116 ticks is a roll: the first note is kept and `span` reaches
forward to the last.

`checks.py`: `checks(source, chart) -> [Check]`: more than two hand notes at one tick (feet are
kick and hihat_pedal); notes on one drum faster than 32nds outside rolls; unmapped pitches; tempo
changes. Offers a `delete` fix for the third hand note. Never applies anything.

`midi_writer.py`: `write_hits(recording) -> bytes`; `Recording(title, bpm, played_hits)`,
`PlayedHit(at, drum, velocity)`; also `write_song(source) -> bytes`, used to build the starter
content. `read_midi(write_song(source))` must give the same source back.

## 3. notation

`shapes.py`: `Line(x1, y1, x2, y2, width, role, note_id)`, `Ellipse(x, y, rx, ry, angle, filled,
role, note_id)`, `Text(x, y, text, size, role, note_id, anchor)`, `Path(points, closed, filled,
width, role, note_id)`. Units are staff spaces; y grows downward; y=0 is the **top staff line**, 4
the bottom. `role` is one of `staff note stem label section accent sticking`; `note_id` None or an id.

`layout.py`: `ChartLine(bars, notes, sections, width, show_sticking, previous_bar)` is the input of
a style; `previous_bar` is the bar before the line, so a change of meter at a line start is drawn.
`line_bars(bars, per_line) -> [[Bar]]`. Each bar has its own pad of 1.4 before its first tick, outside
the tick scale:

    k = (width - 3.5 - 1 - 1.4 * len(bars)) / line_ticks
    x_at(chart_line, tick) = 3.5 + 1.4 * (bars before it in the line + 1) + (tick - line_start) * k

The bar line is at `x_at(bar.start) - 1.4`. A head is drawn at `note_x`, which is `x_at` kept 0.8
from both bar lines, so very late notes of a crowded bar do not touch the next one. The playhead uses the same function: constant speed within
a bar, a step of 1.4 at the bar line. `tick_at_x` is the inverse, used for clicks; a click in a pad
gives the bar's first tick.

`rhythm.py`: `beat_rhythm(beat_input) -> [RhythmEvent]`, `RhythmEvent(tick, note_ids, value, dots,
tuplet, length)`; `note_ids` empty means a rest and `length` is in ticks. For each beam group:

1. Collect onsets in `[start - 24, end - 24)`, so a note played slightly early belongs to the beat it
   is meant for. The same rule decides its bar and line. Chords within 20 ticks are merged. Notes keep their own tick for drawing x only in
   `heads`; in `full` they are drawn at the snapped slot.
2. Try divisions: simple beats 1, 2, 4, 3, 6, 8; dotted beats 1, 3, 6, 12, 2, 4. Take the first
   where every onset is within 24 ticks of its own distinct slot. If none fits, take the division
   with the smallest total error among those with distinct slots, else 8 or 12, merging onsets that
   share a slot into one chord.
3. A note lasts to the next onset or the end of the group. Write it as the longest value that fits
   in {1, 2, 3 dotted, 4, 6 dotted, 8} slots, and fill what is left with rests. Leading gaps are
   rests. Simple-beat divisions 3 and 6 are tuplets (3 and 6); dotted-beat 2 and 4 are tuplets.
   Length is `ticks = slots * group_ticks / division`. The **written** length of a tuplet is
   `ticks * 3 / 2` (simple 3 and 6) or `ticks * 2 / 3` (dotted 2 and 4). `value` is its denominator (1,
   2, 4, 8, 16, 32) and `dots` is 1 when it is one and a half times a plain value.
4. A group with no onsets is a rest of that length. An empty bar is one whole-bar rest.

`full.py` `line_shapes(chart_line) -> [Shape]`: staff, clef bars, bar lines, time signature at the
start and at changes, bar numbers, section names, heads, one stem per chord (up, to y = -3.2 or 1.8
above the highest head), beams per group (1, 2 or 3 levels, stubs for lone short notes, flags for a
single note), rests, dots, tuplet number with bracket, accents above the beam, ghost parentheses,
grace notes small and slashed before the head, roll slashes on the stem, stickings under the staff,
ledger line for crash. `heads.py`: same API and same staff, numbers, sections, heads, accents,
parentheses, stickings, plus light beat lines; no stems, beams, rests or tuplets.
A roll longer than one note value has a wavy line to its end, in both styles, and `full`
writes no rests under it.
`glyphs.py` holds what both share: `head_shapes(note_head)`, `rest_shapes`, `staff_shapes`.

## 4. judging

```
Windows(on_time, late)                                  seconds; STRICTNESS dict: relaxed .060 .180,
                                                        standard .040 .140, strict .025 .100
Target(note_id, pass_index, at, drum, level, ornament, span)       at and span in run seconds
Grade(target, state, offset, velocity)                  state: waiting on_time early late soft loud missed
Extra(at, drum, pass_index, velocity, moment)
Hit(at, drum, velocity, level, moment)                  level None: dynamics not graded
JudgeSetup(targets, windows, grades_dynamics)           GridSetup(step, windows)
Judging(setup, grades, extras, streak, best_streak, last)
Last(drum, offset, state)
```

`offset = hit.at - target.at`: negative is early. `moment` is the clock time of the hit; the view
fades wait shadows by it.

`timed.py`, `waiting.py`, `grid.py` each expose `start`, `on_hit`, `on_time`, `rewind`, `extend`.
`matching.py` holds what they share: the search (`bisect` on target time), `rewind` and `extend`.
Return the same object if nothing changed.

- **timed.on_hit**: nearest waiting target of the drum with `abs(offset) <= late`; ties go to the
  earlier. State from offset, then level: only on time, with `grades_dynamics` and a hit level that
  is lower gives `soft`, higher gives `loud`. With no waiting target, a hit inside the ornament
  window of an already graded target of that drum re-grades it if its `abs(offset)` is smaller and
  is otherwise ignored; so a flam's grace note cannot spoil the main note. The window is
  `[at - span - late, at + on_time]` for flam and drag, `[at - on_time, at + span + on_time]` for a
  roll. Anything else is an `Extra`.
- **timed.on_time(judging, at)**: waiting targets with `target.at + late < at` become missed.
- **listening**: `timed` without dynamics, and without anything the user did not play: `on_time`
  does nothing, so no note is missed, and a hit that would be an `Extra` is ignored.
- **extend(judging, targets)**: appends a loop pass and drops passes older than the last two.
- **rewind(judging, at)**: grades with `target.at >= at` go back to waiting, extras from then on go.
- **waiting**: the open chord is every waiting target at the smallest open time (within 20 ms).
  A hit on a drum of the chord marks it on_time, if `hit.at` (set to the playhead by the player) is
  within 0.14 s of it; anything
  else is an `Extra` (drawn as a fading shadow). `hold_at(judging)` is the time the playhead may
  not pass. `on_time` does nothing.
- **grid**: `start(grid_setup)`. Every hit makes a grade against the nearest grid point, with a
  made-up target whose `note_id` is None. Nothing is missed or extra.

`score.py`: `Summary(score, stars, counts, mean_offset, spread, best_streak)`,
`Counts(on_time, early, late, soft, loud, missed, extra)`;
`summarise(judging) -> Summary`, `pass_summary(judging, pass_index)`, `drum_scores(judging) ->
[DrumScore(drum, score, mean_offset, count)]`, `bar_scores(bar_input) -> [BarScore(bar_index, score,
early_late, missed)]`, `offset_histogram(judging) -> [int]`, 10 ms bins from `-late` to `+late`.
`score = 100 * max(0, full + half / 2 - 0.2 * extras) / notes`, where on_time is full and early, late,
soft and loud are half. Running accuracy counts only graded notes. Score is a float 0 to 100,
shown rounded down. Stars at 60, 80, 95. No targets: score 0.

`trainer.py`: `TrainerSetup(song_bpm, start_bpm, end_bpm, step, step_unit, success_score, needed)`,
`Trainer(setup, tempos, step_index, successes, done)`; `begin(trainer_setup)`,
`after_pass(trainer, score)`, `tempos(trainer_setup)` always ends exactly on `end_bpm`; percent
steps are of the song tempo, rounded to at least 1 BPM.

`calibration.py`: `median_offset(judging)`, measured with calibration 0; the player later subtracts it
from every hit. `velocity_ranges(velocity_samples) -> Thresholds`: midpoints between the medians of soft, medium and hard hits.

## 5. stats

Input is a list of `RunRecord` from `store/model.py`. `best_by_tempo(run_records)`, `best_score`, `trend`
(last 10), `is_new_best`, all only on runs of the whole song and per strictness.
`weak_spots.py`: `weak_bars`, `weak_section`, `weak_drums` over the last 5 runs, mean score per bar,
worst first, only those under 90; ties by position. `calendar.py`: `month_days(calendar_input)`.
`suggestions.py`: `suggest(suggestion_input) -> [Suggestion(kind, title, detail, bar_range, bpm)]`:
loop the weakest section if under 85; raise tempo if score >= 90 and below 100%; always retry.

## 6. audio

```
Pcm(samples, rate)                       array (frames, 2), read-only; one-shots float32, backing int16
OutputPort(rate, now, close)             FillRequest(frames, moment): moment the first frame is heard
Buses(backing, drums, hits, click, count) gains 0 to 1; a muted bus is 0; count is the count-in
Shot(frame, pcm, gain, bus)              frame counted from the start of the range
Cue(tick, bus, drum, level, accented)    a Shot before it has a sound; made by session/plan.py
Timeline(start, lead, length, gap, loops, range_start)
Play(timeline, backing, lead_shots, shots)   Halt()   Strike(pcm, gain)   SetBuses(buses)   Shift(origin)
Backing(pcm, origin)                     origin: index in pcm of tick 0
Reading(frame, moment)                   Segment(frame, run_frame, rolling)
```

All `Timeline` fields are frames. Run frame 0 is the start of pass 0. Play begins at run frame
`start - lead`. With `loops`, pass k covers `k * (length + gap)` onward; without, there is one pass.
The engine keeps rolling after the end; the session decides when to halt.

Examples: the whole song from bar 9 is `start` = frames of bar 9, `range_start` = 0, `length` = song.
Resuming in pass 3 of a loop is `start = 3 * (length + gap) + bar offset`. Before run frame `start` only
lead shots sound, never the bar before. A pass's shots may lie in `[length, length + gap)`, which is
how a count-in between passes clicks. Pass times are always computed from these whole frame counts,
so targets and sound agree after many passes.

`mixer.py`: `mix(mix_state, frames) -> array`, called only by the callback; `MixState` is the one
mutable object, a plain local of the engine closure. For each block:

1. Drain commands.
2. Rolling: copy backing by index `origin + range_start + inside`, clipped to the buffer, silent
   during lead and gap. At a loop seam the old pass continues past its end, fading out over 10 ms,
   while the new one fades in over 2 ms. The same 2 ms fade-in applies to every start.
3. Take due shots from `schedule.shots_in_order(play)`, a generator that yields lead clicks and
   then each pass's shots in run frames, for ever when looping, skipping shots before `start`. Start them at their exact sample.
4. Add voices (at most 48, oldest dropped), clip to -1..1, advance the frame counters.

On `Halt`, scheduled voices and backing fade over 10 ms and a non-rolling segment is published.
Live strikes ring on. `Shift` changes the origin with the 2 ms fade. A backing of None is silence;
backing samples are scaled from int16 per block.

`engine.py`: `open_engine(engine_setup) -> Engine(send, readings, segments, rate, now, switch, close,
last_callback)`; `rate`, `now` and `last_callback` are functions. `switch(output_request)` is allowed
at any time: it closes the port, drops queued commands, halts the mixer, opens the new one and keeps
the frame counter. `output_device.open_output` refreshes the device list first. Renders are cached by
rate, so a changed rate renders again. `devices.watch()` gives each player a `lost_device()`: it
reports once when the last callback is over 0.5 s old or a used MIDI device disappears. The
one-second poll then reopens the output; while only the silent fallback runs, it retries when
nothing is playing. `send` puts on a `SimpleQueue`; `readings` and `segments` are `deque(maxlen=…)`.
`clock.py` (pure): `ClockLine(frame, moment, rate)`, `adapt(clock_line, reading)`: move 2% of the
error; jump if the error is over 20 ms. `ClockView(clock_line, segments)`; `run_seconds(clock_view, moment)`: device frame at the
moment, then the latest segment at or before it (bisect); a stopped segment returns its fixed place.

`output_device.py`: `open_output(output_request, fill) -> Outcome(output_port)`, where
`fill(fill_request)` returns the samples, with `sounddevice.OutputStream`,
`dtype="float32"`, `latency="low"`, `blocksize=128` on Mac and 0 on Windows. Moment heard is
`now() + (outputBufferDacTime - currentTime)` if that is between 0 and 1 s, else plus
`stream.latency`. `now` is `time.perf_counter`. `list_outputs()` returns `OutputDevice(name, index,
rate)` for one host API: Core Audio, or WASAPI with `WasapiSettings(auto_convert=True)`.
`refresh_outputs()` re-initialises PortAudio and must only run with no stream open.
`output_silent.py`: `open_output` runs `fill` from a thread at real speed.
`open_stepped(output_request, fill) -> SteppedPort(port, advance)`: no thread; `advance(seconds)`
calls `fill` and moves its clock. Tests use this.

`app` sets `sys.setswitchinterval(0.0005)`. During play the garbage collector is disabled and it
runs once at every halt.

**Sounds.** `synth.py`: envelopes, noise, sine sweeps, filters by FFT, `NOTE_STYLES` for General
MIDI program families (piano, organ, guitar, bass, strings, brass, lead, pad, bell). Everything is
deterministic (`default_rng(seed)`), normalised to 0.9 peak, and cached.
`drum_pcm(DrumRequest(drum, rate))`, `click_pcm(ClickRequest(accented, rate))`.
Velocity becomes gain `(velocity / 127) ** 1.5`; levels in guide drums are 35, 85, 120.

**Backing.** `render(backing_request) -> Outcome(pcm)`;
`BackingRequest(song_id, bpm, song_bpm, rate, backing_notes, audio_path, length)`. Renders are of the
whole song; `backing_none` returns `Outcome(None, None)`. The player keeps the newest two renders by
song, tempo and rate. `backing_midi` adds cached notes into the buffer, note lengths
rounded to 20 ms so the cache works. `backing_audio`: decode with PyAV to 32-bit float stereo at the
engine rate (kept for the current song), then `Signalsmith.Stretch`, `preset(2, rate)`,
`timeFactor = bpm / song_bpm`, **processed in 0.1 s chunks with `time.sleep(0)` between**; at 100%
skip stretching. `process` takes `(channels, frames)`, so arrays are transposed. The player builds
`Backing(pcm, origin)` with `origin = round(audio_offset * rate * song_bpm / bpm)`, or 0 for MIDI, so a
nudge needs no render. `decode.py` catches `av.error.FFmpegError`, which is not an `OSError`.

`worker.py`: `open_worker() -> Worker(submit, results, close)`: one thread; `submit(job)` with
`Job(kind, id, run)`, where `run(should_stop)` checks between chunks; a newer job of the same kind replaces one that has not started, and results
with an old id are dropped by the receiver.

## 7. inputs

`Press(source, code, velocity, moment)`: source `keyboard` or `midi`; code is a key name or pitch;
keyboard velocity is None. `InputPort(status, poll, close)`; `InputStatus(name, connected,
last_moment)`. `Stroke(source, drum, velocity, moment)` is what `on_press` queues for the player, which
turns it into a `Hit`: it converts the time, subtracts the calibration and sets the level.

`on_press`, built in `app.py`, also appends every raw press to `presses`, a `deque(maxlen=64)` that the
settings page drains for Learn and the level meter.


- `keyboard.py`: `connect(input_request, on_press)` installs an event filter on the QApplication
  (assign `eventFilter` on a `QObject`; tested). Ignore auto-repeat, events with Ctrl, Alt or Cmd,
  and everything while a text or number field has focus. Every key that can be bound is emitted and
  consumed at first sight, because Qt offers an unconsumed key once per ancestor widget. Stamp: keep
  `offset = min(offset, now() - event.timestamp() / 1000)`, stamp `event time + offset`; on Windows,
  or if the timestamp is 0, stamp `now()`. Key names come from `QKeySequence(key).toString()`.
- `midi_device.py`: `list_devices()`, and `connect` with `rtmidi2.MidiIn`; the callback stamps
  first, then keeps only note-on with velocity above 0. `poll()` is called by a 1 s timer: it
  compares `get_in_ports()` with the wanted name, reopens, and reports changes.
- `mapping.py`: `Mapping(keys, pitches)`: `keys` dict key name -> drum, `pitches` dict pitch -> drum.
  `drum_for(mapping, press)`, `bind_key` (swaps if used; asserts `not is_reserved(key)`, which the page checks first and explains),
  `bind_pitch` (moves the pitch), `unbind_pitch`. `RESERVED_KEYS`, `SHORTCUTS` (section 10).
- `presets.py`: `Preset(name, pitches, built_in)`. General MIDI is `CHART_PITCHES` plus 57 and 55
  crash. Roland: 36 kick, 38 snare, 40 snare_rim, 37 cross_stick, 42 22 closed, 46 26 open, 44 pedal,
  48 50 tom_1, 45 47 tom_2, 43 58 floor_tom, 49 55 57 52 crash, 51 59 ride, 53 bell. Yamaha: 36, 38,
  40 rim, 37 cross, 42, 46, 44, 48 50, 47 45, 43 41, 49 55 57 52, 51 59, 53. Alesis: 36, 38, 40 rim,
  37 cross, 42, 46 23, 44 21, 48 50, 45 47, 43 41, 49 57 55, 51 59, 53. `preset_for(device_name)`
  picks by vendor word in the name.

## 8. store

`paths.py`: `Places(library, pointer)`. Default library `~/My Drum Tutor`. The pointer file is
`location.json` in `~/Library/Application Support/My Drum Tutor` or `%APPDATA%\My Drum Tutor`.
The environment variable `MY_DRUM_TUTOR_HOME` overrides both and is used by every test.

`codec.py`: `encode(record)` is `asdict`; `decode(record_class, doc)` ignores unknown keys and uses
field defaults for missing ones, so old data keeps loading. Nested fields are decoded by the caller. JSON
turns number keys into text, so decoders of pitch-keyed dicts convert them back with `int`.
`write_atomic(file_write)`: temporary file in the same folder, `fsync`, `os.replace`.

`database.py`: `open_database(path)`; WAL, `foreign_keys=ON`, `synchronous=FULL`; `PRAGMA
user_version` and a list `MIGRATIONS`, each run in a transaction.

```sql
users(id INTEGER PRIMARY KEY, name TEXT, color TEXT, last_used REAL, preferences TEXT)
song_preferences(user_id, song_id, favourite INTEGER, bpm REAL, PRIMARY KEY(user_id, song_id))
runs(id INTEGER PRIMARY KEY, user_id, song_id, started_at TEXT, bpm REAL, song_bpm REAL,
     first_bar INTEGER, whole INTEGER, strictness TEXT, source TEXT, device TEXT, score REAL,
     summary TEXT, grades TEXT, hits TEXT)
free_sessions(id INTEGER PRIMARY KEY, user_id, started_at TEXT, bpm REAL, meter TEXT, grid TEXT,
     seconds REAL, hit_count INTEGER, on_time_share REAL, mean_offset REAL)
practice_time(user_id, day TEXT, seconds REAL, PRIMARY KEY(user_id, day))
settings(name TEXT PRIMARY KEY, doc TEXT)
```

Every `user_id` references `users(id) ON DELETE CASCADE`. Indexes on `runs(user_id, song_id)`.

All records are in `model.py`; the other files only read and write them. The first start creates one
user, "Player 1".

- `users.py`: `User(id, name, color)`, `Preferences(strictness, interface_scale, notation_scale,
  bars_per_line, theme, notation_style, show_sticking, loop_count_in, count_in)` with defaults
  `standard, 100, 100, 4, dark, full, True, False, 1`. The last user cannot be removed.
- `settings.py`: shared docs: `InputSettings(source, device, keys, presets, preset_by_device,
  drum_sound_by_device)`, `AudioSettings(output, buses, metronome_on, song_drums_on, backing_on, kit,
  click)`, `CalibrationKey(source, sound, output)` to seconds (joined to text only in the file),
  kit ranges (`Thresholds`) by device, `WindowPlace(x, y, width, height, full_screen)`,
  `Seeded(version)`.
- `history.py`: `RunRecord` mirrors `runs`; `add_run`, `runs(run_query)`, `delete_run`,
  `clear_song`, `add_practice_time`, `practice_days`, `add_free_session`.
- `songs.py`: `SongDetails(id, version, title, artist, difficulty, tags, built_in, added_at,
  backing_kind, audio_name, audio_offset, part, recipe, bpm, bar_count, seconds, meter)`; `list_songs`, `load_song`,
  `save_details`, `add_song(new_song)` (temporary folder then rename), `remove_song`, `attach_audio`,
  `sweep()` (removes `.tmp-*` folders at start). A folder that cannot be read is skipped and reported,
  never deleted. `SongRow` for the catalog is built from details plus runs. The last four
  fields are cached so the catalog need not parse MIDI. `remove_song` first deletes the song's `runs`
  and `song_preferences` for all users, which have no foreign key to it.
- `archive.py`: `export_song` / `import_song` (`.drumsong` zip; accepts only `song.json`,
  `chart.mid`, `audio.<known type>`; size limit 500 MB; new id on collision), `back_up`, `restore`
  (`.drumbackup` zip), `move_library`. These return an `Outcome`.

## 9. session

`plan.py` (pure): `RunPlan(chart, bar_range, bpm, start_bar, loops, gap_bars, count_in, mode, rate)`,
`targets_for_pass(run_plan, pass_index)`, `pass_seconds`, `place_at(run_plan, run_seconds) ->
Place(pass_index, tick)`, `timeline(timeline_input) -> Timeline`, `click_cues`, `drum_cues` (the player turns cues into
shots), `count_in_beat(CountInInput(run_plan, start_at, run_seconds))`.

`practice.py` (pure):

```
Practice(options, phase, bpm, mode, loop, start_bar, run_plan, judging, run_at, start_at,
         passes, trainer, hits, played_seconds, message)
phase: stopped preparing count_in playing paused finished
FrameInput(run_at, elapsed, settle, hits, backing_ready, lost_device)   lost_device: text or None
Advance(practice, commands, saves)
commands: Prepare(bpm) StartEngine(run_plan, start_at) HaltEngine()
saves: SaveRun(practice) SavePracticeTime(seconds)
```

`press_play`, `press_restart`, `choose_bar`, `set_tempo`, `set_loop`, `set_mode`, `start_trainer`,
`stop_trainer` take a practice and return an `Advance`; `advance(practice, frame_input)` is called
each frame. `set_tempo` clamps to 25% to 200% of the song's tempo (PR-10).

A hit reaches `advance` later than it sounded: up to a frame, plus the calibration. `settle` is the
largest calibration in use, at least 0, plus 0.03 s, and `judged_until = run_at - settle`. In order:

1. Device loss pauses.
2. The next pass's targets are added once `run_at >= pass end - late - 0.25`.
3. Hits are judged in time order. Hits before `start_at - late`, or inside a gap and further than
   `late` from any target, are dropped: tapping along to the count-in is free.
4. Notes expire at `judged_until`, never at `run_at`.
5. A pass is final when `judged_until` is past its end and its last target plus `late`. The run
   finishes by the same rule.

Wait mode moves `run_at` by `elapsed`, limited by `waiting.hold_at`; the player sets `hit.at = run_at`.
It has no count-in and never starts the engine.

**Pause and resume.** Pausing keeps the start of the interrupted bar, and `rewind` clears its grades. In
a gap it keeps the next pass's start. The resume count-in is always one bar in that bar's meter, even
when `count_in` is 0. During any count-in the playhead stands at the start position.

A run is saved when the mode is Play, `loops` is False, the range ends at the last bar of the song and
the end was reached. Practice time is saved at each stop and every 30 s. Listen mode makes the drums
bus audible without changing the saved toggle.

`player.py` (shell): `open_player(player_setup) -> Player(frame, play, restart, …, on_hit, state)`.
`frame()` is called by the UI timer: read engine clock, drain hits, subtract calibration, call
`advance`, run commands through engine and worker, hand saves to callbacks.
`free_play.py`: the same shape around `judging/grid.py`; `FreePlay(setup, judging, run_at, …)`.
Every hit counts, except in the count-in. Calibration uses it with quarter notes, 100 BPM, and uses the last 8 of 12 clicks.

## 10. ui

**Pattern.** Every view is `make_x(x_setup)`, returning its widget with a `show(view)`. `x_setup` holds
the theme and the intention callables of HLD section 6, nothing else. The controller in `pages/`
builds the view from the store and returns `Screen(widget, show, frame, actions, close)`: `frame`
runs every UI tick, `actions` answers shortcuts and `close` releases what the screen holds. `app.py`
owns navigation: `context.go(Route(name, argument))`.

| View | Fields |
| --- | --- |
| `CatalogView` | rows (`SongRow(id, title, artist, difficulty, bpm, seconds, backing_kind, best, stars, last_played, favourite, built_in, tags)`), filter, detail, user, device |
| `SongDetailView` | row, meter, bar_count, best_by_tempo, trend, section_scores, weakest |
| `PracticeView` | details, chart, practice, preferences, audio settings, mapping, best, user, device |
| `ResultsView` | run, summary, previous best, drum scores, bar scores, histogram, last runs, suggestions |

Other views are defined beside their screen in the same way.
No QWidget subclasses; `widget.paintEvent = paint` and
friends are assigned on instances. Long builders are split into one function per panel.

- `theme.py`: `Theme(window, panel, raised, line, text, dim, accent, on_time, early, late, missed,
  staff, note)`. Dark: `#13151A #1C1F27 #252932 #2E3340 #EEF0F5 #8B90A0 #8E6BFF #3DCC7E #5B9BFF
  #F5A33B #F04D6A #5A6070 #F2F3F7`. Light: `#F4F5F8 #FFFFFF #ECEDF3 #DADCE6 #151821 #5F6577 #6243D9
  #00844F #2360CA #BC6200 #D92E46 #A9AFC0 #10131A`. `style_sheet(theme_request)` builds everything
  from the theme and one base size, `13 * scale.interface` px. "Follow the system" uses
  `styleHints().colorScheme()` and its change signal.
- `scale.py`: `scale_for(scale_request) -> Scale(interface, window)`. `window` is
  `min(width / 1920, height / 1280)`; `interface` is that times the interface scale, and at least
  8/13 so text stays at 8 px or more. The notation unit is multiplied by `window`. Fixed sizes are
  registered with `on_scale(owner, apply)`, and `rescale(window)` applies them again 100 ms after
  the last resize, so an open screen and a running song are not rebuilt.
- `widgets.py`: button, primary button, toggle, segmented choice, slider with value, stepper, card,
  pill, stars, level bars, toast, confirm dialog. All practice-screen controls use `NoFocus`.
- `painter.py`: `paint_shapes(paint_request)`. `chart_view.py`: line cache keyed by line index, with
  the identity of that line's grades, size, scale, theme and style. State marks besides colour
  (SC-2): early `‹`, late `›`, soft `–`, loud `+` above, missed a small bar through the head, extra
  `+` below. Rows visible = `max(1, height // row height)`; the current line sits at row
  `(rows - 1) // 2` except at the ends. Clicking calls `on_bar(index)` or `on_note(id)`.
- `shell.py`: the window: stacked screens, header with user and device, toasts, drag and drop of
  `.mid` and `.drumsong`, size and position, full screen, 7 ms precise timer that calls the current
  screen's `frame`.

Screens follow the mockups. Details that the mockups do not show:

| Screen | Notes |
| --- | --- |
| Catalog | Sidebar: All, Favourites, Recently played, Exercises, Imported, Free play, History, Statistics, user, device, Settings. Filters combine. Every column sorts. A styled `QTableWidget` |
| Practice | An "Edit chart" toggle while stopped: click a note for a small menu (delete, drum, level, sticking, plain); a panel lists fixes with Undo and Undo all. A strictness choice sits by the mode |
| Song editor | Title, artist, difficulty, tags; sections add, rename, move, delete; drum part, mapping, thresholds, dynamics switch; attach audio, which opens Align; export; remove |
| Import preview | Runs `derive` again on each change. Listen plays the song from the preview |
| Align | Waveform from decoded peaks; drag or type bar 1; nudge 1, 10, 100 ms; plays with click and drums |
| Statistics | Minutes per day (30 days), calendar month, accuracy trend, overall weak drums and songs |
| Settings | One file per page. Each page has "Reset to defaults". Display also offers window sizes 1280x800, 1440x900, 1920x1080 and full screen (ST-16). Opened from a song, Back and Esc return to that song with its mode, loop and tempo (`Memory.settings_return`); otherwise they return to the catalog |

**Shortcuts** (Ctrl is Cmd on Mac): Space play; Home restart; Up and Down tempo ±1; Shift+Up and
Shift+Down ±5; Ctrl+0 100%; Ctrl+L select loop; Ctrl+Shift+L clear loop; Ctrl+M metronome; Ctrl+D
song drums; Ctrl+B backing; Ctrl+1 2 3 mode; Ctrl+T trainer; Ctrl+R retry; Return full results or
main action; Ctrl+S save my playing; Esc back; Ctrl+Comma settings; F11 or Ctrl+Shift+F full screen.
Keys that can be bound: letters, digits and punctuation.

## 11. content

A pattern is text, one line per drum, 16 (or 12, or 24) cells per bar:

```
Hh  x-x- x-x- x-x- x-x-
Sn  ---- R--- ---- R---
Bd  o--- ---- o-o- ----
```

`x o` normal, `X O` accent, `g` ghost, `f` flam, `d` drag, `z` roll cell, `R L` normal with sticking,
`r l` ghost with sticking, `>` before a cell is an accent on it. `patterns.py` parses it into a
`Source`; `build.py` writes MIDI with `write_song` and the song record. Bass and chords are
short chord-chart strings (`Am F C G`) played in a style by simple generators.

Content: 20 beats and fills (levels 1 to 4), each 8 to 16 bars with bass and keys backing; 12
rudiments, click only, fully marked R/L; 3 songs of 40 to 72 bars with sections, bass, keys and
guitar. All original. A song in 6/8, one in 3/4, one shuffle with triplets and one double-bass
pattern are among the beats, so every notation feature is exercised by shipped content.

## 12. Errors

User files, devices and disks fail in normal use, so their functions return an `Outcome`, caught at the
one place that touches the outside: `midi_reader`, `decode`, `archive`, `output_device`,
`midi_device`, `songs.load_song`, `songs.add_song`. There is no `except` anywhere else, apart from
`queue.Empty`. `assert` is for our own mistakes.

## 13. Tests

| Area | What must be shown |
| --- | --- |
| chart | format 0 and 1; part detection; rescaling 384 to 960; bars across 4/4 to 7/8; tempo-change warning; each problem text; mapping; thresholds; each fix and its undo; flam, drag, roll; checks |
| notation | rhythm of eighths, dotted, triplets, sextuplets, 6/8, 7/8, syncopation, notes played early across a beat or bar line, empty bars: values in a bar always sum to its length (property test over random onsets); both styles return a head for every note; `x_at` strictly increases and every head is at least 0.8 from both bar lines, at 1 to 8 bars per line |
| judging | window edges at each strictness; chords; ties; extras; a flam played as a flam scores full; dynamics; loop seam early and late; rewind; waiting chords; grid; score formula; trainer |
| audio | exact sample of shots; loop seam index; count-in; halt; clock drift and re-anchor; hit placed correctly across a stop; stretch alignment within 5 ms at 50, 80, 120, 200% and 15 ms at 25%; switching output |
| inputs | mapping swap, reserved keys, presets; key filter; virtual MIDI port with unplug and replug (macOS only, skipped elsewhere) |
| store | round trips, including pitch keys; migration with a second, test-only migration; interrupted import leaves nothing; cascades; removed starter piece stays removed; export, import, backup, restore; unknown and malicious zip entries |
| session | every arrow of the state diagram; what is and is not saved; a 120 ms late hit with +40 ms calibration is late, not missed; tapping in the count-in is free; resume in a loop |
| end to end | real app, stepped silent output, temporary library, offscreen Qt: perfect player scores 100 with 3 stars; a player 60 ms late scores 50; silent player 0; loop, trainer, wait, listen, free play; user switch; import by drop; every screen in both themes saved as an image |

Tests run with `QT_QPA_PLATFORM=offscreen` and never touch the real library, set in `conftest.py`.
The whole suite should stay under 60 seconds.

## 14. As built

Where the code differs from the text above, beyond the corrections made in place.

| Topic | As built and why |
| --- | --- |
| Records | `ChartLine` also carries the previous bar and `RhythmEvent` its length, which beaming and rolls need |
| Recipe | `recipe.mapping` stores only the user's overrides of the default mapping |
| Stored runs | Extra hits are stored with the grades, with state `extra` |
| Audio | Count-in clicks have their own bus, `count`, so muting the metronome keeps the count-in; lead shots are absolute frames; `BackingRequest.length` is in ticks |
| Content | Snare rim uses pitch 40; rolls are written as cells; a flam or drag keeps the bar before it free |
| Ornaments | A fix that changes a grace note regrades it as an ordinary note |
| Import preview | Shows 8 bars a page, 2 per line, with paging, because 20 bars were unreadable at the window size. Align is offered after the song is added |
| Catalog | No decorative waveform |
| Free play | Tempo, meter and grid change only while stopped |
| History | Free-play sessions are listed read-only |
| Dynamics ranges | Two values set by the calibration wizard, not a two-handled slider |
| Watchdog | A missing output is retried every ten seconds, and only while nothing plays, so silent practice is not interrupted |

