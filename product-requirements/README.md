# My Drum Tutor: product requirements

Version 1.0, 30 December 2026. Every requirement here was agreed with Johnny over thirteen
question rounds; the decisions are logged in [open-questions.md](open-questions.md).

## What it is

My Drum Tutor is a desktop app for Mac and Windows that teaches you to play the drum part of a
song. You pick a song from your catalog, read its drum chart on a staff that stays still while a
playhead moves across it, and play along on an electronic drum kit or the computer keyboard.
Every hit is graded in place for timing, and every run is saved so you can see yourself improve.

## Who it is for

A drummer practising alone at home, from first lessons up to intermediate level, who owns an
electronic kit with MIDI output or wants to start on the computer keyboard. It is built for
Johnny and his family first: several people share one computer, each with their own profile,
history and preferences. Nothing in it blocks sharing it with other drummers later. *(Agreed.)*

## Principles

1. **The page stays still.** The chart is laid out like sheet music and never scrolls under your
   eyes. Only the playhead moves, and the page turns between lines.
2. **Practice beats performance.** Slowing down, looping a hard bar and retrying must take one
   action each, without leaving the practice screen.
3. **Honest timing.** Feedback is in milliseconds, early or late, per note. Scoring is calibrated
   to the user's own audio and input delay.
4. **Your own music.** Anything you can get as a MIDI file can become a song in the catalog, with
   an MP3 of the original recording to play along to if you have one.
5. **Works offline, keeps your data local.** No account is needed to practise.

## Status of each requirement

Each requirement has an ID and one of two states. Nothing is left proposed or open.

| State | Meaning |
| --- | --- |
| **Agreed** | In version 1. Johnny asked for it or confirmed it in a question round. |
| **Later** | Wanted, but not in version 1. Version 1 must not make it harder to add. |

## Documents

| Document | Covers |
| --- | --- |
| [research.md](research.md) | What Roland DT-1, Melodics and the local demo do, and what we take from each |
| [01-practice.md](01-practice.md) | The practice screen: chart, playhead, tempo, loop, metronome, modes |
| [02-catalog-and-import.md](02-catalog-and-import.md) | Song catalog, MIDI import, MP3 backing |
| [03-scoring-and-history.md](03-scoring-and-history.md) | Grading, results, history and statistics |
| [04-settings.md](04-settings.md) | Input, mapping, audio, display, theme, shortcuts |
| [05-platform-and-quality.md](05-platform-and-quality.md) | Mac and Windows, performance, data, accessibility |
| [open-questions.md](open-questions.md) | The decision log |

## Mockups

These show one possible look. They are illustrations for discussion, not final designs.

| Screen | Mockup |
| --- | --- |
| Practice (dark theme) | [mockups/practice-screen.svg](mockups/practice-screen.svg) |
| Catalog (dark theme) | [mockups/catalog.svg](mockups/catalog.svg) |
| Full results | [mockups/results.svg](mockups/results.svg) |
| Settings, input and mapping (light theme) | [mockups/settings-input.svg](mockups/settings-input.svg) |
| After a run: summary bar on the chart | [mockups/after-run-summary.svg](mockups/after-run-summary.svg) |
| Speed trainer setup | [mockups/speed-trainer.svg](mockups/speed-trainer.svg) |
| Free play | [mockups/free-play.svg](mockups/free-play.svg) |
| Import preview (light theme) | [mockups/import-preview.svg](mockups/import-preview.svg) |
| Settings, users (light theme) | [mockups/users.svg](mockups/users.svg) |

![Practice screen](mockups/practice-screen.svg)

## The main journey

1. Open the app. It opens as whoever played last; switch user with one click. The catalog
   shows the songs with your own best score on each.
2. Choose a song and press **Practice**.
3. The chart appears. Set the tempo, switch the metronome and the guide drums on or off,
   and optionally mark bars to loop.
4. Press play. After a count-in the playhead moves and you play along. Notes change colour as
   they are graded.
5. At the end you stay on the graded chart, with a summary bar showing your score. The full
   results, with your weakest bars and what to do next, are one click away.
6. The run is added to your own history. Loop, Wait and Listen practice is not saved as runs.

## Out of scope for the first version

- Acoustic drums through a microphone.
- Video lessons, a teacher, or a guided course path.
- Online accounts, cloud sync, leaderboards, a song store.
- Songs whose tempo changes part-way; half-open hi-hat; extra cymbals and percussion.
- Identical instrument sounds on Mac and Windows; a dedicated accessibility pass.

Wanted for a later version: replay of a run, tap-to-align for MP3s, removing drums from an
MP3, and installers.
- Phones and tablets.
- Writing drum charts from scratch (light fixes to imported charts are in).
- Printing or exporting charts as PDF.
- Guided practice plans, daily goals and day streaks.
- A first-run setup guide, a distraction-free view, and controlling the app from spare pads.
