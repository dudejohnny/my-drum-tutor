# Requirement coverage

Every Agreed requirement, where it is met and how it was checked. Paths are under
`src/`; test files under `tests/`.

How to read "Checked":

- **test**: an automated test fails if the behaviour breaks.
- **screen**: only looked at, in an offscreen image in `docs/screens/`.
- **measured**: a figure from `benchmark.py` on one Apple Silicon Mac.
- **code**: written, but no test and no image shows it.
- **NOT VERIFIED**: could not be checked here.

All tests use a simulated, silent audio output, and MIDI is a virtual port or a fake. Nothing was
tried by a person with a real kit, by ear, on Windows or on an Intel Mac.

## Practice

| ID | Code | Checked |
| --- | --- | --- |
| PR-1 | `ui/chart_view.py` | test `ui/test_chart_view.py`; smooth motion by eye NOT VERIFIED |
| PR-2 | `notation/layout.py` | test `notation/test_notation.py`, `ui/test_chart_view.py` (1 to 8) |
| PR-3 | `ui/chart_view.py` | test `ui/test_chart_view.py` |
| PR-4 | `ui/chart_view.py` | test `ui/test_chart_view.py` (current line in the middle) |
| PR-5 | `notation/`, `ui/chart_view.py` | test (labels); screen |
| PR-5a | `ui/song_map.py` | screen practice |
| PR-6, 6a | `notation/glyphs.py`, `full.py` | test notation; screen chart-full |
| PR-6b | `notation/`, Display page | test (marks); screen |
| PR-6c | `chart/midi_reader.py`, `notation/rhythm.py` | test `chart/test_midi.py`, `notation`; screen 3/4, 6/8 |
| PR-6d | `notation/rhythm.py` | test notation (triplets, sextuplets); screen |
| PR-6e | `chart/ornaments.py`, `judging/` | test `chart/test_derive.py`, `judging`, `notation/test_rolls.py` |
| PR-7 | `notation/full.py`, `heads.py` | test (both styles); screen |
| PR-8, 9 | `pages/practice.py`, `pages/practice_live.py`, `ui/practice.py` | test `ui/test_practice.py`; screen |
| PR-10 | `session/practice.py`, `ui/practice.py` | test (25 to 200% clamp); buttons, slider, typing: screen |
| PR-11 | `chart/midi_reader.py` | test `chart/test_midi.py` (warning) |
| PR-12, 13 | `session/`, `pages/practice.py` | test session, `ui/test_results.py`; clicking two bars: test `ui/test_everyday_actions.py` |
| PR-13a | `session/plan.py`, `audio/mixer.py` | test `audio`, `session` |
| PR-13b | `session/practice.py` | test `ui/test_end_to_end.py` (loop) |
| PR-14 | `session/plan.py`, `audio/click_*.py` | test (accent, toggle); volume: test settings; heard: NOT VERIFIED |
| PR-15, 16 | `session/player.py`, `audio/mixer.py` | test toggles are kept; heard: NOT VERIFIED |
| PR-17 | `session/plan.py` | test audio and session; beats on screen: screen |
| PR-18 | `session/practice.py`, `judging/` | test `ui/test_end_to_end.py`, session, `judging` (Listen marks no misses) |
| PR-19, 19a | `judging/trainer.py`, `pages/trainer.py` | test `judging`, `ui/test_trainer.py` |
| PR-20 | `session/practice.py` | test session, `ui/test_practice.py` |
| PR-21 | `ui/practice.py`, `ui/meter.py` | screen practice |
| PR-21a | `pages/practice.py`, `ui/chart_view.py` | test (extras judged); drawing: screen |
| PR-21b | `pages/practice.py` | test `ui/test_practice_controls.py` (appears and fades) |
| PR-22 | `ui/kit_view.py` | test (keys reach the screen; lighting: `ui/test_everyday_actions.py`) |
| PR-23, 25 | `session/practice.py` | test session, `ui/test_practice.py` |
| PR-26, 27, 28 | `session/free_play.py`, `judging/grid.py`, `pages/free_play.py` | test `ui/test_free_play.py`, session |

## Catalog and import

| ID | Code | Checked |
| --- | --- | --- |
| CA-1, 2 | `pages/catalog.py`, `ui/catalog.py` | test `ui/test_catalog.py`; screen |
| CA-3 | `ui/catalog.py` | test (search, filters, sort, favourite) |
| CA-4 | `ui/catalog.py`, `stats/` | screen; the weakest-section button: test `ui/test_everyday_actions.py` |
| CA-5 | `content/` | test `content/test_content.py` |
| CA-5b | `content/` | 20 beats, 12 rudiments, 3 songs (test). **Not yet approved by Johnny**; never listened to |
| CA-5c | `content/` | test `content` |
| CA-6 | `shell.py`, `pages/import_preview.py` | test `ui/test_end_to_end.py` (drop); file dialog: code |
| CA-7 | `chart/midi_reader.py` | test `chart/test_midi.py` |
| CA-7a | `chart/derive.py`, `ui/song_form.py` | test derive; the two sliders: screen |
| CA-8 | `ui/import_preview.py` | test `ui/test_import.py`; screen |
| CA-9 | `chart/midi_reader.py`, `ui/song_editor.py` | test `ui/test_import.py` |
| CA-10, 10a | `chart/derive.py`, `pages/chart_editing.py` | test derive, `ui/test_import.py` |
| CA-10b | `chart/checks.py` | test `chart` |
| CA-10c | `chart/derive.py`, `ui/chart_fixes.py` | test derive, `ui/test_import.py` |
| CA-11 | `store/songs.py`, `pages/catalog.py` | test `store`; the confirmation: `ui/test_everyday_actions.py` |
| CA-12 | `audio/decode.py`, `backing_*.py` | test `audio/test_backing.py` (MP3, MIDI); FLAC, M4A, OGG NOT VERIFIED |
| CA-13 | `pages/align.py`, `ui/align.py` | test `ui/test_align.py`; by ear NOT VERIFIED |
| CA-14 | `audio/backing_audio.py` | test (note positions at 25 to 200%); sound quality NOT VERIFIED |
| CA-15 | `audio/backing_audio.py` | by design: the file is played as it is |
| CA-16 | `chart/`, `ui/song_form.py` | test `chart`, `ui/test_import.py` |
| CA-17 | `store/archive.py` | test `store` round trip; between two computers NOT VERIFIED |
| CA-18 | `store/paths.py`, Library page | test `store`, `ui/test_users_and_library.py` |

## Scoring and history

| ID | Code | Checked |
| --- | --- | --- |
| SC-1, 3, 4 | `judging/timed.py`, `matching.py` | test `judging` |
| SC-2 | `ui/chart_view.py` | screen (colour and mark) |
| SC-5 | `session/player.py`, `judging/calibration.py` | test session, `ui/test_input_settings.py` |
| SC-6, 6a | `judging/score.py` | test `judging`, `ui/test_practice.py` (100, 50, 0) |
| SC-7 | `judging/matching.py` | test `judging` |
| SC-7a | `judging/calibration.py`, Input page | test `ui/test_input_settings.py`; on a real kit NOT VERIFIED |
| SC-7b | `chart/derive.py` | test derive |
| SC-8 | `session/practice.py` | test session, end to end |
| SC-8a | `ui/summary.py` | test `ui/test_practice.py`; screen |
| SC-9, 10, 11 | `ui/results.py`, `judging/score.py`, `ui/plots.py` | test `ui/test_results.py`; screen |
| SC-12a | `pages/common.py`, `chart/midi_writer.py` | test `ui/test_practice_controls.py` |
| SC-13 | `stats/suggestions.py` | test `stats`, `ui/test_results.py` |
| SC-14 | `store/history.py` | test `store`, session |
| SC-14a | `session/`, `store/history.py` | test session, `ui/test_history.py` |
| SC-15, 15a, 16 | `pages/history.py`, `statistics.py`, `stats/` | test `ui/test_history.py`, `stats`; screen |
| SC-17 | `pages/history.py` | test `ui/test_history.py` |

## Settings

| ID | Code | Checked |
| --- | --- | --- |
| ST-1 | `devices.py` | test (both); keyboard-only and MIDI-only filtering: code |
| ST-2 | `inputs/midi_device.py`, `devices.py` | test with a virtual port and a fake; a real USB kit NOT VERIFIED |
| ST-3, 4 | `inputs/mapping.py` | test `inputs`, `ui/test_input_settings.py` |
| ST-5 | `pages/settings/input_mapping.py` | test `ui/test_input_settings.py` |
| ST-6 | `inputs/presets.py` | test; vendor note numbers on real modules NOT VERIFIED |
| ST-7, 7a | `chart/drums.py`, `inputs/mapping.py` | test `inputs`, `chart` |
| ST-7b | `chart/derive.py` | test derive (map or ignore) |
| ST-8 | `ui/settings/input.py`, `ui/kit_view.py` | screen; the meter moving: code |
| ST-9 | `pages/calibrating.py` | test with simulated 30 ms delay; with real hardware NOT VERIFIED |
| ST-11 | Audio page, `audio/output_device.py` | test (simulated); reopening the real default, silently: run by hand |
| ST-12 | Audio page | test `ui/test_settings_pages.py`; heard: NOT VERIFIED |
| ST-13, 13a | `devices.py` | test calibration keys; app silent in module mode: `ui/test_everyday_actions.py` |
| ST-14 | `audio/kit_*.py`, `click_*.py` | test settings and distinct sounds; by ear NOT VERIFIED |
| ST-15 | `ui/theme.py` | test; screen; following a system change: code |
| ST-16 | `app.py`, Display page | test sizes and stored window; real full screen NOT VERIFIED |
| ST-17a | `ui/scale.py`, `app.py` | test `ui/test_settings_pages.py`, `ui/test_chart_view.py` |
| ST-17, 18, 19 | Display page | test `ui/test_settings_pages.py`, `ui/test_chart_view.py` |
| ST-22 | `store/archive.py`, Library page | test `store`, `ui/test_users_and_library.py`; moving from the page: `ui/test_everyday_actions.py` |
| ST-23 | `inputs/mapping.py`, `ui/shell.py` | test (no clash, reserved keys); Ctrl shows as Cmd on Mac |
| ST-25 | settings pages | test (audio, display); input page reset: code |

## Platform and quality

| ID | Code | Checked |
| --- | --- | --- |
| PL-1 | | macOS only. **Windows NOT VERIFIED** |
| PL-2 | | macOS 26 on Apple Silicon only. Older macOS, Intel, Windows NOT VERIFIED |
| PL-3 | `__main__.py` | test `test_shell.py` (smoke run) |
| PL-4, 11 | whole app | code: no network import anywhere in `src/` |
| PL-6 | `ui/chart_view.py` | measured offscreen, see below; a real display and a five-year-old laptop NOT VERIFIED |
| PL-7 | `devices.py`, `audio/mixer.py` | measured in software, see below; acoustic delay NOT VERIFIED |
| PL-8 | `inputs/` | code: moment taken in the input callback |
| PL-9 | `session/`, `audio/clock.py` | test (simulated clock and calibration). With real hardware NOT VERIFIED |
| PL-10 | | measured, see below |
| PL-12 | `store/codec.py`, `database.py` | test (atomic import, migrations, old documents); power cut NOT VERIFIED |
| PL-13, 13b | `store/users.py`, Users page | test `ui/test_users_and_library.py`, `store` |
| PL-13a | `store/model.py` | test `store` |
| PL-13c | `ui/header.py` | test `ui/test_practice_controls.py` |
| PL-14 | `devices.py` | test `ui/test_faults.py` (simulated); pulling a real cable NOT VERIFIED |
| PL-15 | `chart/midi_reader.py` | test `chart`, `ui/test_import.py` |
| PL-16 | messages in `pages/`, `devices.py` | code |

## Measured

One run of `uv run python -m src.benchmark` on the development Mac. Start-up and
frames are offscreen; the callback figures are on the default output with every bus at zero.

| What | Result | Target |
| --- | --- | --- |
| First start, writing the built-in pieces | 1.17 s | under 3 s |
| Cold process start on a new library to 10 frames (`--smoke`, 3 runs) | 1.1 to 1.8 s | under 3 s |
| Open the longest song | 0.08 s | under 1 s |
| Import preview of a MIDI file | 0.06 s | under 2 s |
| Work per frame while playing, 1440x900: typical, 99th, worst | 2.8, 9.4, 12.7 ms | under 16.7 ms |
| Work per frame while playing, 1920x1080: typical, 99th, worst | 3.2, 7.8, 8.6 ms | under 16.7 ms |
| Audio callback gap, idle: typical, worst | 2.67, 2.72 ms | under 10 ms |
| Audio callback gap while rendering backing: typical, worst | 2.65, 3.54 ms | under 10 ms |
| Output delay reported by PortAudio, plus one block | 11.2 + 2.7 ms | under 15 ms |

## Known limits

- With no usable audio output at all, the app retries every ten seconds while nothing plays, and
  each try blocks the window for about 0.36 s.
- Spin boxes and combo boxes have the plain Fusion arrows.
