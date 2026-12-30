# 1. Practice screen

This is the screen where the user spends nearly all their time.

![Practice screen](mockups/practice-screen.svg)

The mockup shows, top to bottom: the song title bar with the current user and the connected
device; the **song map**
with sections, the loop region and the current position; four lines of chart with four bars
each, the loop over bars 6–7 and the white playhead in bar 7; the transport bar; and a strip
with live accuracy, the last hit's timing and the kit with its key bindings. On the chart,
`>` marks accents, parentheses mark ghost notes, R/L under bar 16 are sticking marks, and the
red note with a `+` in bar 6 is a wrong hit.

## Chart and playhead

| ID | Requirement | State |
| --- | --- | --- |
| PR-1 | The chart does not scroll or slide during play. Lines and notes stay where they are; a playhead moves smoothly from left to right across the current line. | Agreed |
| PR-2 | The chart is laid out in lines of whole bars. The user chooses how many bars each line holds (1 to 8, default 4). | Agreed |
| PR-3 | The number of lines visible at once follows from the window size and the notation scale. | Agreed |
| PR-4 | The current line is kept in the middle of the visible lines: the user sees the line just played above it and the upcoming line below it. When the playhead finishes a line, the lines jump up by one in a single instant step; nothing ever slides. At the start and end of a song the current line may be the first or last one shown. | Agreed |
| PR-5 | Each bar shows its bar number. Section names (Intro, Verse…) appear above the bar where they start. | Agreed |
| PR-5a | A **song map** strip above the chart shows the whole song at a glance: sections, the loop range, the current position, and a coloured trace of how each bar went. It is display only. | Agreed |
| PR-6 | The chart uses drum notation on a five-line staff: round heads for drums, crosses for cymbals and hi-hat, a circled cross for open hi-hat, each drum on its standard line or space. | Agreed (as in the demo) |
| PR-6a | The chart shows dynamics: an accent mark over accented notes and parentheses around ghost notes. | Agreed |
| PR-6b | **Sticking marks**: a note can carry a small R or L under it, saying which hand or which foot plays it. They can be shown or hidden. Double-bass patterns use ordinary kick notes; the R/L marks tell the feet apart. | Agreed |
| PR-6c | The chart handles time signatures other than 4/4 (such as 3/4, 6/8, 12/8, 5/4, 7/8), including a change of time signature inside a song. Bars per line still counts whole bars. | Agreed |
| PR-6d | The chart draws triplets and other tuplets with brackets, and shuffle or swing rhythms as written. | Agreed |
| PR-6e | The chart draws flams, drags and rolls. Each is graded as its one main note; the grace notes are not graded. | Agreed |
| PR-7 | By default notes are drawn with stems, beams and rests so rhythms read like printed sheet music. A setting switches to the demo's simpler "heads only, spaced by time" view. | Agreed |

## Tempo

| ID | Requirement | State |
| --- | --- | --- |
| PR-8 | The user can change the playback speed. Tempo is set while the song is stopped or paused. | Agreed |
| PR-9 | The current tempo is always visible in BPM, together with its percentage of the song's original tempo. | Agreed |
| PR-10 | Speed range is 25% to 200% of the original, in steps of 1 BPM (buttons, a slider, typing a number, and keyboard shortcuts). One action resets to 100%. | Agreed |
| PR-11 | Songs whose tempo changes part-way are not required to work in version 1. Such a file can be imported, with a warning that it may not play correctly. | Agreed |

## Loop

| ID | Requirement | State |
| --- | --- | --- |
| PR-12 | The user can select a range of whole bars and practise it in a loop. | Agreed |
| PR-13 | The loop is set on the chart: the user turns on loop selection, clicks the first bar and then the last bar. The loop range is highlighted on the chart. One action clears it. | Agreed |
| PR-13a | By default a loop is seamless: the last bar runs straight into the first, in time. A setting adds a count-in (1 bar) between passes. | Agreed |
| PR-13b | Each pass is graded separately. The screen shows the pass number and the accuracy of the last pass and the best pass. Loop passes are not saved to history. | Agreed |

## Sound while practising

| ID | Requirement | State |
| --- | --- | --- |
| PR-14 | **Metronome** on/off, with its own volume. It clicks on every beat of the bar, follows the practice tempo and accents beat 1. There are no subdivision options and no separate visual beat. | Agreed |
| PR-15 | **Song drums** on/off: whether the user hears the chart's drum part played by the app. With it off, the only drums the app plays are the user's. For a song whose MP3 is the original recording, the recorded drums are part of the audio and stay audible; the toggle then adds or removes the app's guide drums on top. | Agreed |
| PR-16 | **Backing** on/off and volume: the other instruments, from MIDI or from the song's MP3. | Agreed |
| PR-17 | A count-in before play starts: 0, 1 or 2 bars of metronome clicks, with the beats shown on screen. | Agreed |

## Modes

| ID | Requirement | State |
| --- | --- | --- |
| PR-18 | Three modes, chosen on the practice screen. **Play** (default): the song runs, the user is graded, and the run is saved to history. **Wait**: the playhead stops at each note until the right drum is hit; there is no timing grade. **Listen**: the song plays with its drums and the user may play along and see which notes were hit, early or late. No note is marked as missed, wrong hits are not shown, and nothing is scored or saved to history. | Agreed |
| PR-19 | **Speed trainer**, for a loop or a whole song. The user sets a start tempo, an end tempo, how many BPM (or percent) to add at each step, the score that counts as a success (90% by default, adjustable from 60% to 100%), and how many successes are needed at one tempo before stepping up: 1, 2 or 3. A failed pass repeats the same tempo. The screen shows the current step and the successes so far, for example "96 BPM · 1 of 2". | Agreed |
| PR-19a | In the speed trainer the required successes must be in a row: a failed pass resets the count. The tempo never steps back down by itself. | Agreed |

### Speed trainer setup

![Speed trainer](mockups/speed-trainer.svg)

The setup asks what to practise, the start and end tempo, the step, the success score and how
many successes in a row are needed. The staircase previews the climb, and the strip below it
is what the practice screen shows while the trainer runs.

## Transport and feedback

| ID | Requirement | State |
| --- | --- | --- |
| PR-20 | Play, stop and restart from the beginning. While stopped, clicking a bar (outside loop selection) sets where play starts; it then starts there after the count-in. Space toggles play/stop. | Agreed |
| PR-21 | During play the screen shows running accuracy, the current streak of on-time notes, and the timing of the last hit in milliseconds on an early–late meter. | Agreed |
| PR-21a | **Wrong hits in Play mode**: a hit on the wrong drum, or where nothing is expected, is drawn on the staff as a mistake note on the line of the drum that was hit, at the moment it was hit. It stays on the chart until the next pass or run. | Agreed |
| PR-21b | **Hit shadow in Wait mode**: while the playhead waits, a wrong hit appears as a translucent shadow note on the line of the drum that was hit, next to the expected notes, and fades away completely after about a second. For a chord, the expected notes that have been hit are marked so the user sees which ones are still missing. | Agreed |
| PR-22 | A row (or picture) of the kit shows each drum with its key or pad and lights up when hit. | Agreed |
| PR-23 | Pausing is allowed. Resuming gives a count-in. History does not record that a run was paused. | Agreed |
| PR-25 | Tempo and loop range are changed while the song is stopped or paused. Changing them during play is not required. | Agreed |

## Free play

![Free play](mockups/free-play.svg)

The grid stays still and a playhead moves across it, as on the practice screen. Each hit is a
dot on its drum's row, left of the grid line when early and right when late.

| ID | Requirement | State |
| --- | --- | --- |
| PR-26 | A **free-play** screen needs no song: the user sets a tempo, a time signature and a note grid (quarters, eighths, triplets, sixteenths) and plays to the metronome. | Agreed |
| PR-27 | In free play every hit is graded against the nearest grid position and shown as early, on time or late, with the same timing meter and timing-spread chart as in song practice. | Agreed |
| PR-28 | A free-play session is saved to history with its tempo, duration and a timing summary (share of hits on time, average offset), and adds to practice time. | Agreed |
