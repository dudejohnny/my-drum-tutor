# 5. Platform and quality

## Platforms

| ID | Requirement | State |
| --- | --- | --- |
| PL-1 | The app runs on macOS and on Windows with the same features and the same look. | Agreed |
| PL-2 | Supported versions: macOS 13 or later on Apple Silicon and Intel; Windows 10 and 11, 64-bit. | Agreed |
| PL-3 | In version 1 the app is started from its project folder with `uv run my-drum-tutor`, on both Mac and Windows. | Agreed |
| PL-3a | Installers (a signed app for macOS, a setup program for Windows) that need no other tools come later, when the app is shared with others. Nothing in version 1 may make that harder. | Later |
| PL-4 | The app works fully offline. | Agreed |

## Timing and performance

The numbers here are targets to measure against. Missing one is a bug to investigate, not a
reason to hold back version 1.

| ID | Requirement | State |
| --- | --- | --- |
| PL-6 | Target: the playhead moves smoothly at the display's refresh rate, at least 60 frames per second, on a five-year-old laptop. | Agreed |
| PL-7 | Target: the delay between a hit arriving and its drum sound starting is under 15 ms on Mac, and under 20 ms on Windows with a low-latency audio driver. | Agreed |
| PL-8 | Hits are timestamped when they arrive, so grading does not depend on how busy the screen is. | Agreed |
| PL-9 | Target: grading accuracy after calibration is within ±5 ms. | Agreed |
| PL-10 | Target: the app starts in under 3 seconds and opens a song in under 1 second. Importing a typical MIDI file takes under 2 seconds. | Agreed |

## Data

| ID | Requirement | State |
| --- | --- | --- |
| PL-11 | Songs, history and settings are stored on the user's computer only. Nothing is sent anywhere. | Agreed |
| PL-12 | Settings and history survive app updates. A crash or power cut never corrupts the library; at worst the run in progress is lost. | Agreed |

## Users

![Users](mockups/users.svg)

| ID | Requirement | State |
| --- | --- | --- |
| PL-13 | The app has **user profiles**, for a household sharing one computer. A profile has a name and a colour. Profiles can be added, renamed and removed; removing one deletes its history after a confirmation. There are no passwords. | Agreed |
| PL-13a | **Personal to each user**: history, best scores, weak spots, practice time and calendar, favourites, strictness level, last tempo used per song, interface and notation scale, bars per line, and theme. | Agreed |
| PL-13b | **Shared by all users**: the song catalog with its chart fixes and sections, kit mappings and presets, timing and velocity calibration, audio devices and volumes. | Agreed |
| PL-13c | The app opens as the user who played last. The current user's name and colour are always visible at the top of the catalog and practice screens, and one click switches user. | Agreed |

## Robustness

| ID | Requirement | State |
| --- | --- | --- |
| PL-14 | Unplugging the MIDI device or the audio output during a run pauses the run and tells the user what happened; it never crashes or silently keeps grading. | Agreed |
| PL-15 | A MIDI file that cannot be read gives a plain explanation (for example "this file has no drum notes") and leaves the catalog unchanged. | Agreed |
| PL-16 | Error and status messages are short, say what happened and what to do next. | Agreed |
