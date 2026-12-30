# 3. Scoring and history

![Results](mockups/results.svg)

The mockup shows the full results screen, one click from the summary bar that appears on the
chart after a run: the score with stars, the count of each kind of hit and
a timing-spread chart, accuracy per drum, a bar-by-bar map with the weakest section outlined,
the last ten runs, and suggested next steps.

## Grading a hit

| ID | Requirement | State |
| --- | --- | --- |
| SC-1 | Every expected note ends in one state: **on time**, **early**, **late** or **missed**. A hit that matches no expected note is an **extra**. Listen mode only marks on time, early and late. | Agreed (as in the demo) |
| SC-2 | Each state has its own colour, shown on the note itself as soon as it is graded: on time green, early blue, late amber, missed red, extra red with a mark. Colours also differ in shape or mark so they do not rely on colour alone. | Agreed |
| SC-3 | Default windows: on time within ±40 ms; early or late up to ±140 ms; beyond that the note is missed. | Agreed |
| SC-4 | Three strictness levels change the windows: Relaxed (±60 / ±180 ms), Standard (±40 / ±140 ms), Strict (±25 / ±100 ms). The level is stored with each run, and best scores are kept per level. The numbers may be tuned after trying them on a real kit. | Agreed |
| SC-5 | Timing is corrected by the calibrated latency of the user's input and audio output (see ST-9). | Agreed |

## Score

| ID | Requirement | State |
| --- | --- | --- |
| SC-6 | A run's score is a percentage. A note that is on time and at the right dynamic counts fully. A note that is early or late, or on time but too soft or too loud, counts half. A missed note counts nothing, and each extra hit subtracts a small penalty. One, two and three stars are awarded at 60%, 80% and 95%. | Agreed |
| SC-6a | Sticking marks are a hint only. The app cannot tell which hand or foot was used and does not grade it. | Agreed |
| SC-7 | **Dynamics count.** Each expected note has a dynamic level: ghost, normal or accent. A hit that is on time but at the wrong level (an accent played softly, a ghost note played loudly) is marked "too soft" or "too loud" and scores partly. With keyboard input, which has no velocity, dynamics are not graded. | Agreed |
| SC-7a | The velocity ranges that count as ghost, normal and accent are calibrated per kit (the user plays a few soft, medium and hard hits), because modules differ. | Agreed |
| SC-7b | Dynamics grading can be switched off for a single song (see CA-7a); the score for that song then depends on timing only. There is no global switch. | Agreed |
| SC-8 | Only **Play-mode runs outside a loop** are scored into history. Listen mode, Wait mode and loop practice (including the speed trainer on a loop) show their feedback on screen and are not saved as runs. | Agreed |

## Results after a run

![Summary bar after a run](mockups/after-run-summary.svg)

When a run ends the chart stays in place with every note graded, and the summary bar replaces
the transport controls.

| ID | Requirement | State |
| --- | --- | --- |
| SC-8a | When a run ends the user **stays on the chart**, which keeps its graded notes. A summary bar shows the score, stars, and the counts of each kind of hit, with one action to retry and one to open the full results. | Agreed |
| SC-9 | The full results screen, one click from the summary bar, shows: score and stars; counts of on time, early, late, too soft, too loud, missed and extra; average timing offset; longest streak; and whether it is a new best at this tempo. | Agreed |
| SC-10 | A timing-spread chart shows whether the user tends to rush or drag. | Agreed |
| SC-11 | Accuracy is broken down per drum and per bar. Clicking a bar sets it as the loop. | Agreed |
| SC-12 | **Replay**: the user can watch the chart again with their own hits drawn against the expected notes, and hear what they played. Not in version 1. | Later |
| SC-12a | **Record my playing**: the user's hits in a run can be saved as a MIDI file. Saving audio is not in version 1. | Agreed |
| SC-13 | The results suggest a next step: loop the weakest section, retry, or raise the tempo. | Agreed |

## History

| ID | Requirement | State |
| --- | --- | --- |
| SC-14 | Every saved run belongs to the user who played it and records: song, date and time, tempo, range played (whole song or from a given bar), strictness, input device, score and the full per-note result. | Agreed |
| SC-15 | A history screen lists all runs, filterable by song and date. A statistics screen shows practice time per day, a calendar of practice days, and accuracy trends. There is no daily goal and no day-streak counter. | Agreed |
| SC-14a | **Practice time** is all the time the song or metronome was running, in any mode (Play, Wait, Listen, loops, free play), counted per user. It feeds the statistics and calendar even when no run is saved. | Agreed |
| SC-15a | **Weak spots**: the app points out the bars, sections and drums the user misses most, per song and overall, and offers to loop them. | Agreed |
| SC-16 | For each song the app shows the best score at each tempo and a trend of recent runs. | Agreed |
| SC-17 | The user can delete a single run or clear a song's whole history, after a confirmation. There is no CSV export. | Agreed |
