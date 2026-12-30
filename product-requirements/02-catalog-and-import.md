# 2. Catalog and import

![Catalog](mockups/catalog.svg)

The mockup shows a sidebar with library filters, the song list with level, tempo, length, type
of backing, best score and last-played date, and a detail panel for the selected song with its
score trend and per-section results.

## Catalog

| ID | Requirement | State |
| --- | --- | --- |
| CA-1 | The app opens on a catalog of songs the user can practise. | Agreed |
| CA-2 | Each song shows title, artist or collection, tempo in BPM, length, difficulty, type of backing (MIDI, MP3, or click only), best score and when it was last played. | Agreed |
| CA-3 | The user can search by text, filter by difficulty, backing type and "not played yet", sort by any column, and mark favourites. | Agreed |
| CA-4 | Selecting a song shows its details: sections, score trend, best score per tempo, and buttons to practise, listen, or jump straight into the weakest section. | Agreed |
| CA-5 | The app ships with original content written for it, so there are no rights issues: (a) a graded set of basic beats and fills with MIDI backing; (b) rudiments and warm-ups as click-only exercises; (c) a few full songs with MIDI backing. | Agreed |
| CA-5b | Version 1 ships a small starter set: about 20 beats and fills, 12 rudiments and 3 full songs. They are drafted as MIDI for the app and each one is approved by Johnny before it ships. | Agreed |
| CA-5c | Every built-in piece carries sticking marks (R/L for hands and feet) wherever the sticking matters: all rudiments, fills, and any double-bass pattern. | Agreed |

## Importing MIDI

![Import preview](mockups/import-preview.svg)

The preview shows the song details, the detected drum part, the backing and its alignment, the
dynamics thresholds, the chart, the drums found, notes that are not on the kit with a choice
for each, and suggested checks that change nothing until the user picks one.

| ID | Requirement | State |
| --- | --- | --- |
| CA-6 | The user can import a Standard MIDI File (format 0 or 1) into the catalog by a file dialog or by dragging the file onto the window. The file is copied into the app's library; the original is not changed. | Agreed |
| CA-7 | The app detects the drum part automatically (channel 10 first, then tracks named like drums) and lets the user choose another channel or track if the guess is wrong. | Agreed |
| CA-7a | On import each drum note is given a dynamic level from its MIDI velocity: ghost, normal or accent. The thresholds can be adjusted per song in the preview, and dynamics can be turned off for a song whose velocities are unreliable. | Agreed |
| CA-8 | An import preview shows the chart, the detected tempo and time signature, which drums were found, and any notes that cannot be mapped to the kit, before the song is added. | Agreed |
| CA-9 | Title, artist, difficulty and tags are filled from the file where possible and can be edited later. | Agreed |
| CA-10 | Unusual MIDI drum notes (for example a second crash or a cowbell) can be mapped to a kit drum or ignored, per song. | Agreed |
| CA-10a | **Light chart fixes**, made by the user: delete a note, change which drum a note is, mark a note as accent, normal or ghost, and add or change a note's R/L sticking mark. There is no full chart editor. | Agreed |
| CA-10b | The app never changes a chart by itself. It may point out likely problems (an unplayable chord, a note no drum is mapped to) and offer a fix, but nothing is changed until the user agrees to that specific fix. | Agreed |
| CA-10c | Fixes are stored on top of the imported file, so the user can see what was changed and undo any fix or all of them. | Agreed |
| CA-11 | The user can remove a song from the catalog, after a confirmation. Its history is removed with it. Built-in pieces are ordinary catalog entries and can be removed the same way. | Agreed |

## Backing music

| ID | Requirement | State |
| --- | --- | --- |
| CA-12 | A song's backing can be **MIDI** (the other tracks of the file, played by the app's built-in instrument sounds) or an **audio file** (MP3; also WAV, FLAC, M4A, OGG). | Agreed (MIDI and MP3) |
| CA-13 | The user can attach an audio file to any song. An alignment step lines the audio up with the chart: the user sets where bar 1 starts in the audio, checks it against a click and the chart's drums, and can nudge it in small steps. | Agreed |
| CA-13a | Tap-to-align for recordings whose tempo drifts away from the MIDI chart. Not in version 1; added if real songs need it. | Later |
| CA-14 | Audio backing follows the practice tempo without changing pitch. | Agreed |
| CA-15 | The usual audio is the **original recording, with its drums**. The user plays over it. The recorded drums cannot be muted; "Song drums" only controls the app's guide drums (see PR-15). | Agreed |
| CA-15a | Make a drumless version of an MP3 on the user's computer by separating the drum stem, so "Song drums off" can truly silence them. Not in version 1; the song format leaves room for a second audio file. | Later |
| CA-16 | A song can have sections (name and bar range). They come from MIDI markers when present, and the user can add, rename, move and delete them in the app. | Agreed |

## Song files

| ID | Requirement | State |
| --- | --- | --- |
| CA-17 | A song with its chart, audio, alignment, sections, chart fixes, sticking marks and details can be exported as one file and imported on another computer, Mac or Windows. | Agreed |
| CA-18 | The library lives in one folder the user can find, back up and move. | Agreed |
