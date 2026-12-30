# My Drum Tutor: high-level design

Status: reviewed (section 12 records what the review changed). It covers every **Agreed** requirement in
[product-requirements](../product-requirements/README.md). Requirement IDs are in brackets.

## 1. The design in one page

- One Python process with a Qt window. No server, no network.
- **The audio device is the clock.** Everything that needs "where are we in the song" asks the
  audio engine, never a timer. The playhead, the grading and the sound cannot drift apart.
- **A pure core, a thin shell.** Reading a chart, laying out notation, grading, scoring and
  statistics are plain functions over frozen dataclasses. Sound, MIDI ports, files, the database
  and Qt live in the shell.
- **Options are plug-ins by agreement.** Where there are several ways to do one thing, each way
  is its own file exposing the same function names. One table picks between them. No base classes.

```mermaid
flowchart LR
    subgraph shell_in [Shell: input]
        KEYS[Computer keyboard]
        PADS[MIDI kit]
        FILES[MIDI and audio files]
    end
    subgraph core [Pure core]
        CHART[chart]
        JUDGE[judging]
        NOTATION[notation]
        STATS[stats]
    end
    subgraph shell_out [Shell: output]
        ENGINE[audio engine]
        STORE[(store)]
        UI[ui screens]
    end
    SESSION{{session}}

    FILES --> CHART --> SESSION
    KEYS -- hits --> SESSION
    PADS -- hits --> SESSION
    PADS -- own drum sound --> ENGINE
    KEYS -- own drum sound --> ENGINE
    ENGINE -- song position --> SESSION
    SESSION --> JUDGE --> SESSION
    SESSION -- grades --> UI
    CHART --> NOTATION --> UI
    SESSION -- finished run --> STORE --> STATS --> UI
```

## 2. Components

Each is a package that can be read, tested and replaced on its own. The arrow of dependency
always points at the core: the core imports nothing from the shell, Qt, numpy or the database.

| Package | Job | Pure? | Requirements |
| --- | --- | --- | --- |
| `chart` | Drums, notes, bars, sections, tempo and time arithmetic; reading a MIDI file into a chart; ornaments; mapping, dynamics thresholds, user fixes, checks; writing hits as MIDI | yes (bytes in, chart out) | CA-6 to CA-10c, CA-16, PR-6c to PR-6e, PR-11, SC-12a |
| `notation` | Turns the bars of one line into drawing shapes | yes | PR-1 to PR-7, ST-19 |
| `judging` | Matches hits to notes, windows, dynamics, score, stars, trainer steps, free-play grid, calibration result | yes | SC-1 to SC-7b, PR-18 to PR-21b, PR-26, PR-27 |
| `stats` | Best scores, trends, weak spots, practice calendar, next-step suggestions | yes | SC-9 to SC-16 |
| `audio` | The engine and clock, output devices, drum sounds, clicks, backing | no | PR-14 to PR-17, CA-12 to CA-14, ST-11 to ST-14, PL-7 |
| `inputs` | Keyboard and MIDI devices to timed presses; mapping and presets | mapping is pure | ST-1 to ST-9, PL-8, PL-14 |
| `store` | Song folders, the database, settings, profiles, backup, song export | no | CA-17, CA-18, SC-14, SC-17, ST-22, PL-11 to PL-13c |
| `content` | The starter set, written as text patterns and built into MIDI files | yes | CA-5 to CA-5c |
| `session` | One practice sitting: wires clock, hits and judging; play, pause, loop, end | core step is pure | PR-12 to PR-25, SC-8 |
| `ui` | Screens and widgets. Draws state, sends intentions | no | all screens |
| `app` | The top-level script: opens everything, holds the plug tables, starts the UI | no | PL-3, PL-13c |

## 3. Plug points

Each row is a real choice in the requirements. Files in one row expose the same functions.

| Choice | Files | Agreed API |
| --- | --- | --- |
| Notation style (PR-7) | `notation/full.py`, `notation/heads.py` | `line_shapes(chart_line) -> [Shape]` |
| How hits are judged (PR-18, PR-27) | `judging/timed.py` (Play, loops), `judging/listening.py` (Listen), `judging/waiting.py` (Wait), `judging/grid.py` (free play, calibration) | `start(judge_setup)`, `on_hit(judging, hit)`, `on_time(judging, at)`, `rewind(judging, at)`. Each returns a new `Judging`, or the same object when nothing changed |
| Backing (CA-12) | `audio/backing_midi.py`, `audio/backing_audio.py`, `audio/backing_none.py` | `render(backing_request) -> Pcm` |
| Drum-kit sound (ST-14) | `audio/kit_acoustic.py`, `audio/kit_electronic.py` | `drum_pcm(drum_request) -> Pcm` |
| Metronome sound (ST-14) | `audio/click_wood.py`, `audio/click_beep.py` | `click_pcm(click_request) -> Pcm` |
| Hit source (ST-1) | `inputs/keyboard.py`, `inputs/midi_device.py` | `connect(input_request, on_press) -> InputPort` |
| Audio output | `audio/output_device.py`, `audio/output_silent.py` | `open_output(output_request, fill) -> OutputPort` |

`InputPort` and `OutputPort` are frozen dataclasses whose fields are functions (`close`, `now`, …),
as in the demo. Every sound request carries the sample rate.

`output_silent` keeps correct time with no sound. It is used when the computer has no audio
output. The output port also supplies the clock (`now`) with which every hit is stamped, so a test
can step the silent output by hand and the whole application runs deterministically.

A table in `app.py`, such as `NOTATIONS = {"full": full, "heads": heads}`, is the only place that
names the alternatives. Adding one means one new file and one new entry.

## 4. Key decisions

### 4.1 Time

A chart is stored in **ticks**, 960 to a quarter note, always. Imported files are rescaled once.
A song has one tempo, the first in the file; later changes are ignored with a warning (PR-11). Two
functions in `chart` convert between ticks and seconds, always from absolute ticks, so errors
never add up.

```mermaid
flowchart LR
    M[moment<br/>perf_counter] -- smoothed line --> D[device frame<br/>never stops]
    D -- latest segment before it --> R[run seconds<br/>counts through all loop passes]
    R -- layout of passes --> T[pass number and tick]
```

1. **Moment to device frame.** The output stream is open for as long as the app runs. Its
   callback notes when each block will be heard. A slowly adapting straight line through those
   notes follows clock drift and re-anchors after a dropout.
2. **Device frame to run seconds.** Each start or stop publishes one `Segment(frame, run_frame,
   rolling)`. A hit is converted with the segment that was active *when it was
   played*, so a hit read after a pause is still placed correctly.
3. **Run seconds to tick.** Run seconds never jump back: loop pass 2 follows pass 1. A pure
   function gives the pass and the tick.

Every hit is stamped on arrival with the same clock (PL-8). MIDI is stamped in the driver's
callback. For keys, Qt's event time is moved onto our clock with the smallest offset seen so far.
The session then subtracts the calibrated delay (SC-5), and sorts hits from all sources by time.

### 4.2 Sound

One audio callback mixes: the backing buffer, scheduled one-shots (metronome, guide drums) and
live one-shots (the user's hits), each with its own volume.

- **Backing is rendered ahead** into memory at the practice tempo on a worker thread, then played
  by index. A loop is index arithmetic with a 10 ms crossfade at the seam (PR-13a). Tempo only
  changes while stopped (PR-8), so rendering ahead fits; pressing play early shows "Preparing…".
  Requests are coalesced: only the newest matters, and work is done in chunks of 0.1 s
  so it never starves the audio callback. At most two renders are kept.
- **Alignment is an index offset**, not part of the render, so nudging an MP3 is instant (CA-13).
- **MP3 at another tempo** uses Signalsmith Stretch. Measured here on a click track, it kept the
  exact length and note positions from 50% to 120%. At 25% single clicks moved by up to 13 ms, which
  is accepted at that speed. FFmpeg's
  `atempo` was 16 to 86 ms off, which would have spoiled grading (CA-14).
- **MIDI backing uses small built-in synthesised instruments** made with numpy. They are modest,
  but there is no sound file to download, license or ship. The same is true for drums and clicks.
- The user's own hits go straight from the input thread to the engine, not through the UI (PL-7).
  In *Module* setup they are simply not sent (ST-13).
- The engine runs at the output device's own sample rate. The device list shows one host system
  per platform: Core Audio on Mac, WASAPI on Windows.

### 4.3 Chart stays still

Bars are laid out in lines of N bars. Horizontal position is **proportional to time** in both
notation styles, so the playhead moves at a constant speed within a bar and one function maps time
to x.
`notation` returns shapes (line, ellipse, text, path) that carry a note id, measured in staff
spaces, so scaling belongs to the painter alone. The painter works in layers:

1. the line, cached as an image and redrawn only when one of its notes, the size, the scale or the
   theme changes; a note's colour comes from its grade;
2. the loop highlight, extras, wait shadows and the playhead, drawn every frame.

**Ornaments** are recognised when the chart is derived. Notes on one drum closer than 45 ms before
a main note are its grace notes: one is a flam, two or three a drag. Four or more notes on one drum
faster than 32nds are a roll. The stored file is never altered (CA-10b).

### 4.4 A song on disk

```
<library>/
  tutor.db                 history, profiles, preferences, settings, favourites
  songs/<song id>/
    song.json              details, sections, drum mapping, thresholds, fixes, alignment
    chart.mid              the imported file, never modified
    audio.mp3              optional backing recording
```

The chart is always **derived**: `chart.mid` + mapping + thresholds + fixes. Fixes are a list on
top of the file, so undo is removing an entry (CA-10c). Stickings that ship with built-in pieces
are text events inside `chart.mid`, so "undo all fixes" keeps them. A note is identified by its
tick in the original file and its original MIDI pitch, which stay valid when the mapping changes.

- **The song folders are the catalog.** The database has no song table; runs carry the song id.
  Removing a song deletes its history, then its folder.
- **Folders appear whole.** Imports are built in a temporary folder and renamed into place, so a
  failure leaves the catalog unchanged (PL-15). `song.json` is replaced atomically.
- **The database is SQLite**, for crash safety and cascading deletes of users and runs (PL-12,
  PL-13). It records its schema version and is migrated step by step.
- **A song file (CA-17)** is the zipped folder. Only the known file names are read back, and it
  gets a new id if that id is taken. A later drumless stem is one more file (CA-15a).
- **Backup** copies the database through SQLite's own backup function. Restoring or moving
  prepares the new folder first and then switches the one-line pointer file in the system's
  application-data folder (ST-22).
- **Starter content** is installed once and that is recorded, so a removed piece stays removed.

### 4.5 Grading

A run is an immutable `Judging` value: the expected notes with their states, plus extras. The UI
compares by identity to know what to redraw.

- A hit takes the nearest unclaimed note **of the same drum** inside the window.
- The score is `(full + half / 2 - 0.2 x extras) / notes`, never below zero.
- Timing is judged first. Only an on-time note can become too soft or too loud, so each note
  counts once (SC-6, SC-9).
- An ornament is one graded note. Other hits on that drum within its span are ignored, not extras,
  because playing the ornament correctly must not cost points (PR-6e).

**Loops need no special judging.** Notes of pass *k* are expected at their time plus *k* pass
lengths, on the unbroken run-seconds line. The next pass is added before the current one ends, so
an early hit on its first beat finds its note, and a late hit on the last beat still finds the old
one. A pass, and equally a run, is **final** only when its last late window has closed; then its
score is computed.

**Two dynamics tables** meet in judging as plain levels (ghost, normal, accent):

| Table | Turns | Stored | Requirement |
| --- | --- | --- | --- |
| Song thresholds | file velocity into the expected level | `song.json` | CA-7a |
| Kit ranges | hit velocity into the played level | shared settings, per kit | SC-7a |

A keyboard hit has no level and is not graded for dynamics (SC-7).

**Calibration** (ST-9) is a short free-play session on quarter notes with no correction; the
result is the median offset. It is signed, and stored per input source, sound setup and output.

**A saved run keeps the raw hits** next to the per-note results. That gives "save my playing"
(SC-12a) now, and replay (SC-12) later without changing old data.

## 5. Threads

| Thread | Owns | Receives | Sends |
| --- | --- | --- | --- |
| Main (Qt) | UI, session, database, `Judging`, mapping | hits and worker results from queues, read every frame | commands to the engine |
| Audio callback | voices and playback position | commands from a queue | clock notes and segments |
| MIDI callback (one per device) | nothing | driver events | hits to the session queue, sounds to the engine queue |
| Worker (one) | nothing | render and import jobs | finished dataclasses |

No locks are written by hand: each resource has one owner, and queues carry frozen dataclasses.
Threads stop on a sentinel.

A port emits a raw `Press(source, code, velocity, moment)`. One `on_press` function, built in
`app.py`, reads the current frozen mapping, asks the engine for a sound if the setup is *App*, and
queues the hit. Learn and the level meter use the same raw presses (ST-5, ST-8).

```mermaid
sequenceDiagram
    participant Pad as MIDI thread
    participant Engine as Audio callback
    participant Session as Session (main thread)
    participant Screen
    Pad->>Engine: play snare now (App sound only)
    Pad->>Session: Hit(snare, velocity, stamped moment)
    loop every screen frame
        Session->>Engine: where are we?
        Session->>Session: grade queued hits, expire missed notes
        Session->>Screen: Judging + position
    end
```

## 6. The practice session

```mermaid
stateDiagram-v2
    [*] --> Stopped
    Stopped --> Preparing: play
    Preparing --> CountIn: backing ready
    Preparing --> Stopped: Space
    CountIn --> Playing
    CountIn --> Paused: Space, or device unplugged
    Playing --> Playing: next loop pass
    Playing --> Paused: Space, or device unplugged
    Paused --> CountIn: Space
    Paused --> Stopped: restart, new tempo or loop, bar clicked
    Playing --> Finished: last late window closed
    Finished --> Preparing: retry, or next trainer pass
```

The session has a pure step, `advance(practice, frame_input) -> Advance(practice, commands,
saves)`. The shell runs the commands and saves.

- **Stopping and pausing are one thing.** Space halts the song and keeps the run open. Resuming
  counts in and continues from the start of the interrupted bar, whose grades are cleared with
  `rewind`.
- **Wait mode does not use the engine's timeline.** The session moves the playhead by elapsed time
  up to the next unfinished chord and holds it there. Correct hits slightly ahead of the note
  count, so a player in time is never held. It is silent apart from the user's own drums.
- **The speed trainer is a series of ordinary runs**, each with one bar of count-in at its own
  tempo. Success is only known after the last late window closes, so passes cannot be seamless.
  The backing for the next tempo is prepared during the current pass.
- **Practice time** is counted while counting in or playing, and saved at every stop and every 30
  seconds (SC-14a).

### Screens

Each screen is a function that builds widgets and returns a small record of functions. It gets the
data to show and the intentions it may send; it never opens files, ports or the database.

| Screen | Shows | Intentions |
| --- | --- | --- |
| Catalog | songs with the user's bests, detail panel | practise, listen, loop weakest, import, export, edit, remove, favourite |
| Practice | header, song map, chart, transport or summary bar, live stats, kit row | play, restart, tempo, loop, toggles, mode, trainer, edit note |
| Speed trainer setup | options and staircase | start, cancel |
| Results | score, hits, spread, drums, bars, last runs | loop a bar or section, retry, speed up, save MIDI |
| Free play | grid, session numbers | play, tempo, time signature, grid |
| Import preview | details, chart, drums found, unmapped notes, checks | change any, listen, add, cancel |
| Align audio | waveform, bar 1 marker | set, nudge, check with click |
| History, Statistics | runs; calendar, trends, weak spots | filter, open, delete, loop |
| Settings | seven pages | change, learn, calibrate, reset |

Sizes derive from the font size, so the interface scale is one number (ST-17): the user's setting times
the window's size against 1920x1280 (ST-17a). Colours come from
two theme records, dark and light, applied to Qt's Fusion style on both systems (PL-1, ST-15).

## 7. Libraries

All have ready-made packages for Python 3.13 on Apple Silicon, Intel Mac and 64-bit Windows,
checked on 30 December 2026.

| Library | For | Why this one |
| --- | --- | --- |
| PySide6-Essentials | window, drawing | Same look on both systems, proven in the demo |
| numpy | mixing and synthesis | Fast enough inside an audio callback |
| sounddevice | audio output | Low latency, device choice; 11 ms measured on this Mac |
| rtmidi2 | MIDI input | `python-rtmidi` has no Python 3.13 packages. Tested: 0.1 ms delivery, sees plug and unplug |
| mido | MIDI files | Proven in the demo |
| av (PyAV) | decoding MP3, M4A, FLAC, OGG, WAV | One decoder for every format on both systems |
| python-stretch | tempo without pitch change | See 4.2 |

## 8. Failures

| What happens | What the app does |
| --- | --- |
| MIDI kit unplugged | Port list is checked every second; the run pauses with a message; it reconnects by itself (ST-2, PL-14) |
| Audio output disappears | A watchdog sees the callback stop, pauses the run and says so. The audio system is reopened every second until an output is back |
| No audio output at all | Runs on the silent output and says so |
| Unreadable MIDI or audio file | A normal outcome, not an exception: the reader returns a record with a plain reason, and nothing is written (PL-15) |
| Crash during a run | Only that run is lost; finished data is committed (PL-12) |

## 9. Where the requirements left room

Decided here so that work can continue. Each is easy to change.

1. **Space conflicts.** PR-20 gives Space to play/stop, while the mockups bind it to the kick, and
   ST-23 forbids clashes. Space stays the transport key and the kick defaults to **B**. Binding a
   drum to a shortcut key is refused with a message.
2. **Extra-hit penalty** is a fifth of a note (SC-6 says "small").
3. **Beats in compound time.** 6/8, 9/8 and 12/8 click on dotted quarters; 5/8 and 7/8 on eighths.
4. **Cymbal edges** are extra MIDI notes on crash and ride, not separate chart notes. Rim shot,
   cross-stick and ride bell are separate chart notes.
5. **MIDI note 40** is a plain electric snare in song files, but the rim on Roland kits. Charts
   and kits therefore use separate mapping tables.
6. **A run ended before its last note is not saved**, but its time counts as practice time.
   Changing tempo, loop or start bar while paused ends the run, since a run has one tempo.
7. **Runs from a later bar** are in history but do not count as bests or in trends.
8. **Speed-trainer passes always have a one-bar count-in**, also on a loop. Whole-song trainer
   passes are saved as runs; loop passes are not.
9. **Wait mode is silent** apart from the user's own drums: music that stops at every note is not
   useful, and this keeps the audio engine simple.
10. **Listen mode turns the song drums on**, and marks only the notes the user plays: hit, early or
    late. Notes left out, wrong hits and dynamics are not marked.
11. **Calibration is also kept per input source**, because a keyboard and a kit differ and both can
    be used at once.
12. **Starter content is a draft** until Johnny approves each piece (CA-5b).

## 10. Risks

| Risk | Answer |
| --- | --- |
| Python in the audio callback may stutter | Measured on this Mac: no dropouts at 128-frame blocks while Qt repainted at 145 frames per second beside a busy thread. It needs a 0.5 ms thread switch interval; the default caused 98 ms screen stalls. Garbage collection is held back during play. A benchmark in the repo repeats this while a backing renders |
| A renderer may hold Python's global lock too long | It does: stretching 30 s in one call stopped the audio callback for 260 ms, and macOS did not report a dropout. In chunks of 0.1 s the lock is held about 1 ms and notes stay within 0.3 ms. All rendering works in such chunks, and the benchmark measures gaps between callbacks instead of trusting the driver |
| Rhythm reading of loosely played MIDI | Notes are drawn on the best-fitting grid per beat but graded at their real time |
| Windows cannot be tested on this machine | Only cross-platform libraries, no per-system code outside `audio/output_device.py`. Needs one manual check on Windows |
| Synthesised instruments sound basic | Behind the backing plug point; a sound-font version can be added as another file |

## 11. Testing

- Core packages: plain unit tests on dataclasses.
- `audio`: the mixer is a function from state to samples, so its output is checked without a device.
- `inputs`: a virtual MIDI port sends hits through the real driver on macOS.
- `store`: temporary folders.
- End to end: the real application on the silent output, with a scripted player who is perfect,
  late, or misses; the test reads the score and history. Screens are also saved as images.

## 12. What the review changed

Reviewed by a Fable agent on 30 December 2026. Main changes: the three-step clock (4.1), judging
on an unbroken timeline so loop seams grade correctly (4.5), a simpler Wait mode and trainer as
separate runs (6), `rewind` and a grid judge (3), raw hits kept with each run, the calibration key,
the two dynamics tables, sample-rate handling, folder and database lifecycle (4.4), ornament
rules (4.3), a steppable test clock (3), the screen list (6), and interpretations 6 to 11.
