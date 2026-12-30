# My Drum Tutor: work plan

Each step is one commit on the branch `drum-tutor-v1`. A step is done when its tests pass together
with all earlier ones, `uv run ruff check` and `uv run ruff format --check` are clean, and the smoke
run passes: `python -c "import src"` up to step 11, then `uv run my-drum-tutor --smoke`, which
opens the window offscreen on a temporary library, runs 10 frames and exits 0. Section numbers refer to [lld.md](lld.md).

```mermaid
flowchart LR
    A[1-5 core] --> B[6-9 devices and store]
    B --> C[10-11 session]
    C --> D[12-15 first playable app]
    D --> E[16-24 remaining screens]
    E --> F[25-26 hardening and checks]
```

| # | Commit | Contents | Done when |
| --- | --- | --- | --- |
| 1 | Add dependencies, layout and test setup | `pyproject.toml`, `conftest.py`, import-rule test | `uv sync` works; the package imports |
| 2 | Read MIDI files into charts | `chart/` model, timing, reader, writer (2) | chart tests |
| 3 | Derive charts with mapping, dynamics, ornaments and fixes | `derive`, `ornaments`, `checks` (2) | fixes undo cleanly |
| 4 | Lay out notation in two styles | `notation/` (3) | bar sums property test; both styles share one API |
| 5 | Judge hits, score and train | `store/model.py`, `judging/`, `stats/` (4, 5) | seam, ornament and formula tests |
| 6 | Play sound on one clock | mixer, engine, clock, schedule, outputs, sounds, `benchmark.py` (6) | sample-exact tests on the stepped output |
| 7 | Render MIDI and audio backing | `decode`, `backing_*`, `worker` (6) | alignment test; the benchmark's largest callback gap while rendering, target 10 ms, is in the commit message |
| 8 | Read keyboard and MIDI kits | `inputs/` (7) | virtual port test |
| 9 | Store songs, history, users and settings | `store/` (8) | round trip, crash and cascade tests |
| 10 | Write the starter content | `content/` (11) | every piece reads back; stickings present |
| 11 | Run a practice session | `session/` (9) | state-diagram tests; scripted perfect, late and silent players through the player on the stepped output |
| 12 | Add themes, widgets and the window | `theme`, `widgets`, `shell` (10) | smoke run passes in both themes; the style sheet uses every theme colour |
| 13 | Draw the chart | `painter`, `chart_view`, `song_map`, `kit_view` | every note has a head inside its bar; a line is repainted only when its grades change; images of both styles in `docs/screens/` |
| 14 | Add the catalog | `catalog` | search, filter, sort, favourite |
| 15 | Add the practice screen | `practice`, `summary` | the scripted players again, through the real window; the run is saved |
| 16 | Add results | `results`, `plots` | every number on the mockup; click a bar to loop |
| 17 | Add the speed trainer | `trainer_setup` | steps up and stays on failure |
| 18 | Add import preview and chart fixes | `import_preview`, `song_editor` | drop a file, map notes, add it; fix and undo |
| 19 | Attach and align audio | `align` | nudge is heard at once |
| 20 | Add free play | `free_play` | session saved |
| 21 | Add history and statistics | `history`, `statistics` | filter, delete, calendar |
| 22 | Add input settings and calibration | mapping, Learn, presets, kit picture, timing and velocity calibration | learn, swap, reserved key, preset per device |
| 23 | Add audio, display, shortcuts and about pages | `settings/` | each change applies at once and is kept |
| 24 | Add users, library, backup and restore | `settings/` | switch, add, remove; back up and restore; images of every screen in both themes |
| 25 | Handle unplugged devices and bad files | watchdogs, messages | simulated loss pauses and recovers |
| 26 | Check speed and requirements, write the README | `README.md`, `docs/coverage.md` | targets measured; each Agreed requirement points to its code and test |

A commit holds the step's own files plus the wiring it needs. `product-requirements/` is not touched.
