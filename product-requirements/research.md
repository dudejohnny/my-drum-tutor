# Product research

Researched 30 December 2026 from the vendors' public pages and the local demo. Where a page did
not state something, this document says so instead of guessing.

## Roland DT-1 V-Drums Tutor

Desktop software sold on CD-ROM for Roland V-Drums kits. Roland lists it as discontinued; the
last supported systems are Windows 10 and macOS 10.12, and the Windows build is 32-bit only.

| Area | What it does |
| --- | --- |
| Notation screen | Standard drum notation. A ball bounces along in tempo. A picture of the kit lights each pad as you hit it. "O" and "X" marks on the notation show whether each note was on time. |
| Game screen | Blocks fall toward each pad, for people who cannot read notation. Gives a numeric score. |
| Bar graph | A dynamic bar graph shows the balance of your strokes. |
| Practice tools | Change tempo. Repeat a chosen region. Play drums only, or backing only ("karaoke for drumming"). |
| Content | 60 preset songs and 57 exercise patterns, beginner to intermediate. |
| Import | Standard MIDI Files, format 0 or 1, up to 999 bars, drums on channel 10. Notes shorter than a 16th-note triplet or softer than velocity 20 are not shown. |
| Input | Roland V-Drums only, over USB or a MIDI interface. Keyboard input is not mentioned. |
| Not mentioned | Metronome, count-in, score history, MP3 backing, key or pad remapping. |

Sources: [Roland DT-1 features](https://www.roland.com/global/products/dt-1/features/),
[Roland DT-1 specifications](https://www.roland.com/global/products/dt-1/specifications/).

## Melodics (drums)

A subscription practice app for Mac, Windows, iPad and (drums only) iPhone. It supports
electronic kits, pad controllers and keyboards over MIDI.

| Area | What it does |
| --- | --- |
| Play screen | Notes fall down the screen toward a line per pad. The chart moves; the target stays still. |
| Feedback | Per note, in real time: on time, early or late, shown by colour. A breakdown after each performance compares it with earlier attempts. |
| Scoring | Each note scores by how close to on-time it was. Streaks add to the score and a miss resets the streak. Thresholds award one, two or three stars, and a Platinum star for an all-on-time run. |
| Practice mode | Set loop points, slow the tempo, **Auto-BPM** (speeds up step by step as you improve), **Wait** (playback pauses until you hit the right note), and **Review** (watch and listen to your last performance). |
| Habit | A daily goal (5 minutes by default), day streaks, trophies, and a calendar of practice days. |
| Content | Thousands of lessons grouped into courses, a guided path, rudiments, and covers of popular songs. |
| Setup | Detects connected MIDI devices. "Calibrate Kit" maps the kit's MIDI notes; custom mapping for unusual kits. The computer keyboard works as a fallback. |
| Sound | If you hear your kit through its own module, you turn down the app's "your notes" and "guide notes" to avoid doubled sound. |
| Not mentioned | Importing your own MIDI or audio. Fixed, sheet-music-style notation. |

Sources: [How Melodics works](https://melodics.com/how-it-works),
[Melodics hardware](https://melodics.com/hardware-controls),
[Lesson scoring](https://support.melodics.com/en/articles/15092017-lesson-scoring),
[Using your own electronic drum sounds](https://support.melodics.com/en/articles/6777110-using-your-own-electronic-drum-sounds-with-melodics),
[Roland V-Drums setup guide](https://melodics.com/blog/how-to-set-up-your-roland-v-drums),
[App Store listing](https://apps.apple.com/us/app/id6504540940).

## The local demo, Notes & Drums

A one-hour Python and Qt prototype at `/Users/johnnydude/git/notes-and-drums`, macOS only.

| Area | What it does |
| --- | --- |
| Chart | Three stationary staff lines, each six seconds long. Note position is proportional to time. Note heads only: round for drums, crosses for cymbals, circled cross for open hi-hat. No stems, beams, rests or bar lines; light lines mark the beats. |
| Playhead | A purple line moves across the middle line. When a line ends, the next line jumps into the middle. |
| Grading | Green within 40 ms, blue early, amber late (up to 140 ms), red missed, red with "+" for an extra hit. Counts shown under the chart. |
| Songs | Import a MIDI file and choose its drum channel. The other channels play as backing through Apple's built-in synth. |
| Input | Computer keyboard only, with click-to-remap keys. |
| Missing | Tempo change, metronome, loop, drum-track toggle, MP3, MIDI input, history, settings, Windows. |

## What we take from each

| Idea | From | In our draft |
| --- | --- | --- |
| Chart stays still, playhead moves | Demo, DT-1 notation screen | Core principle, PR-1 |
| Early / late / missed colours with millisecond windows | Demo, Melodics | SC-1 to SC-4 |
| Kit picture that lights up on each hit | DT-1 | PR-22, ST-8 |
| Guide drums and backing switched separately | DT-1 | PR-15, PR-16 |
| Import your own MIDI file | DT-1, demo | CA-6 to CA-10 |
| Loop points and slower tempo | DT-1, Melodics | PR-8 to PR-13b |
| Auto speed-up as you improve | Melodics | PR-19, PR-19a |
| Wait mode | Melodics | PR-18 |
| Review of the last performance | Melodics | SC-12 (later version) |
| Stars from score thresholds | Melodics | SC-6 |
| Practice calendar (without the daily goal and day streak) | Melodics | SC-15 |
| Kit calibration and custom MIDI mapping | Melodics | ST-4 to ST-9, SC-7a |
| Turn off the app's own hit sounds when the module makes them | Melodics | ST-13 |

## Where we can be better

1. **The real recording with a readable chart.** DT-1 plays MIDI backing only; Melodics does not
   let you bring your own songs. We combine an imported MIDI chart with the original recording.
2. **A real history, per person.** Neither DT-1's pages nor the demo keep past scores. We keep
   every scored run, per user, per song, per tempo.
3. **Any kit, or no kit.** DT-1 needs a Roland kit. We accept any MIDI device and the keyboard.
4. **Modern systems.** DT-1 no longer runs on current Macs.
5. **Sheet-music layout with live grading.** Melodics grades well but scrolls falling notes; we
   grade on a page that reads like a printed chart.
