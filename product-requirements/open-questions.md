# Open questions and decision log

## Open questions

Nothing is open. Every requirement in the other documents is marked Agreed or Later.

## Decision log

| Date | Decision | Source |
| --- | --- | --- |
| 30 Dec 2026 | Requirements 1–12 from the first brief are recorded as Agreed. | First brief |
| 30 Dec 2026 | Researched Roland DT-1 and Melodics before drafting; see [research.md](research.md). | Your request |
| 30 Dec 2026 | Q1: built for Johnny first, one profile, shareable later. | Round 1 |
| 30 Dec 2026 | Q2: full notation by default, heads-only view as a setting. | Round 1 |
| 30 Dec 2026 | Q4: MP3s are original recordings with drums; the drums toggle controls the app's guide drums only. | Round 1 |
| 30 Dec 2026 | Q5: Wait mode, Listen mode and Speed trainer are in version 1. Listen mode means the run is not kept in history. Replay moves to a later version. | Round 1 |
| 30 Dec 2026 | Speed trainer: step size is configurable, and stepping up needs 1, 2 or 3 successes at a tempo. | Round 1 |
| 30 Dec 2026 | New: hit shadow, a brief on-staff mark of the drum actually played. | Round 1 |
| 30 Dec 2026 | Q3: the current line stays in the middle; lines jump up one at a time. | Round 2 |
| 30 Dec 2026 | Q4b: MP3 alignment by setting the start point and nudging. Tap-to-align is deferred. | Round 2 |
| 30 Dec 2026 | Q9: Roland and Yamaha kits at home, Alesis available to test. Both sound setups are required: module makes the drum sound, or the app makes all sounds. | Round 2 |
| 30 Dec 2026 | Q16: the fading hit shadow is for Wait mode only. In other modes a wrong hit is drawn as a mistake note that stays. | Round 2 |
| 30 Dec 2026 | Q6: loops are seamless by default; a count-in between passes is a setting. | Round 3 |
| 30 Dec 2026 | Q8: score is based on timing and dynamics (ghost, normal, accent). | Round 3 |
| 30 Dec 2026 | Q7: built-in original content: basic beats and fills, rudiments and warm-ups, a few full songs. | Round 3 |
| 30 Dec 2026 | Q13: per-song trends and bests, practice time and calendar, weak-spot suggestions. No daily goal or day streak. | Round 3 |
| 30 Dec 2026 | Q15: speed-trainer successes must be in a row; tempo never steps down by itself. | Round 4 |
| 30 Dec 2026 | Q12: light chart fixes in the app, made only by the user or with the user's agreement to each one; never automatic. | Round 4 |
| 30 Dec 2026 | Q17: removing drums from an MP3 is for a later version. | Round 4 |
| 30 Dec 2026 | Q10: version 1 is started with `uv run my-drum-tutor`; installers come later. | Round 4 |
| 30 Dec 2026 | Q7b: small starter set (about 20 beats and fills, 12 rudiments, 3 songs), drafted for the app and approved one by one. | Round 5 |
| 30 Dec 2026 | Q8b: three strictness levels; half credit for early, late, too soft, too loud; stars at 60 / 80 / 95%. | Round 5 |
| 30 Dec 2026 | Q11: sections from MIDI markers, editable in the app. | Round 5 |
| 30 Dec 2026 | Q14: hi-hat foot "chick", rim shot, ride bell and cymbal edge are in. Half-open hi-hat and extra cymbals are not. Double bass needs no special notation. | Round 5 |
| 30 Dec 2026 | New: R/L sticking marks for hands and feet, editable by the user, and present in all built-in content. | Round 5 |
| 30 Dec 2026 | Q19: free-play screen and recording my playing are in. PDF export and practice plans are dropped. | Round 6 |
| 30 Dec 2026 | Song export/import as one file is in. Control from the kit, a first-run setup guide and a distraction-free view are dropped. | Round 6 |
| 30 Dec 2026 | Reading from a distance is handled by the scale settings alone. | Round 6 |
| 30 Dec 2026 | After a run the user stays on the chart with a summary bar; full results are one click away. | Round 6 |
| 30 Dec 2026 | Tempo range is 25% to 200% in 1 BPM steps. | Round 7 |
| 30 Dec 2026 | Loop is set by clicking a first and a last bar on the chart; per-pass grading stays. Dragging, section-click and shortcut loop setting are dropped. | Round 7 |
| 30 Dec 2026 | Kept: live stats strip, kit row that lights up, bar numbers and section names, start from any bar, backing toggle and volume, count-in of 0/1/2 bars. | Round 7 |
| 30 Dec 2026 | Pause and resume with count-in; no pause marker in history. Changing tempo or loop during play is not required. | Round 7 |
| 30 Dec 2026 | Catalog: rich song list, search/filter/sort/favourites and the song detail panel are kept. Built-in content is not kept apart from imports. | Round 8 |
| 30 Dec 2026 | Import: drum-part auto-detection, import preview, per-song note mapping and editable details are kept. | Round 8 |
| 30 Dec 2026 | MP3 follows tempo without pitch change; chart fixes are undoable; one library folder. Removing a song removes its history. | Round 8 |
| 30 Dec 2026 | Dynamics thresholds are adjustable per song, with a per-song off switch. | Round 8 |
| 30 Dec 2026 | Grading: colour plus a mark per state, latency-corrected timing and per-kit velocity calibration are kept. No global dynamics switch; the per-song switch stays. | Round 9 |
| 30 Dec 2026 | Full results: score details, timing-spread chart, per-drum and per-bar breakdown and next-step suggestions are all kept. | Round 9 |
| 30 Dec 2026 | Q20/Q21: free play keeps a timing summary in history; recording saves MIDI only. | Round 9 |
| 30 Dec 2026 | New: the app needs user profiles, so history, runs and suggestions are personal. This replaces the earlier "one profile" decision. | Round 9 |
| 30 Dec 2026 | Q22: user profiles without passwords. Personal: progress and practice preferences. Shared: songs, kit mappings, calibration, audio. Opens as the last user, with a switcher in the header. | Round 10 |
| 30 Dec 2026 | History holds only Play-mode runs outside a loop (and free-play summaries). Loop, Wait and Listen practice is not recorded. Runs can be deleted; no CSV export. | Round 10 |
| 30 Dec 2026 | Song map strip and automatic number of visible lines are kept. | Round 10 |
| 30 Dec 2026 | Settings kept: kit picture and level meter, timing calibration, four volumes, choice of sounds, reset per page, fixed shortcut list, backup and restore, library location. | Round 11 |
| 30 Dec 2026 | Settings dropped: hit sensitivity, left-handed layout, ms offsets under notes, colour-blind palette, practice defaults, customisable shortcuts. | Round 11 |
| 30 Dec 2026 | Q24: "Learn" mapping and MIDI device status with auto-reconnect are kept after all. | Round 12 |
| 30 Dec 2026 | Performance numbers are targets, not release blockers. macOS 13+ and Windows 10/11 64-bit. | Round 12 |
| 30 Dec 2026 | Kept: offline with local data only, robustness rules. Dropped: identical sounds on both systems, the accessibility section (grading marks besides colour stay, SC-2). | Round 12 |
| 30 Dec 2026 | Q23: all playing time counts as practice time, in any mode. | Round 12 |
| 30 Dec 2026 | Chart scope: other time signatures, triplets and swing, flams, drags and rolls are in. Tempo changes inside a song are not required. | Round 13 |
| 30 Dec 2026 | Metronome: beat click with accented beat 1, nothing more. | Round 13 |
| 30 Dec 2026 | Speed trainer success is 90% by default. | Round 13 |
| 30 Dec 2026 | Johnny confirmed nothing is missing from the definition. | Round 13 |
