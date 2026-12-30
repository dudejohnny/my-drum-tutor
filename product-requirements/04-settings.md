# 4. Settings

![Settings, input and mapping](mockups/settings-input.svg)

The mockup shows the light theme and the first settings page: the input source and MIDI device,
a table that maps each drum to a keyboard key and to MIDI notes with a "Learn" action, a picture
of the kit that lights up when a pad is hit, timing calibration, where the user's drums sound,
and the velocity ranges for ghost, normal and accent.

Settings open from the catalog and from the practice screen. Changes apply immediately and are
saved automatically. Pages: Input & mapping, Audio output, Display, Users, Library & data,
Shortcuts, About.

## Input and mapping

| ID | Requirement | State |
| --- | --- | --- |
| ST-1 | The user chooses to play with the computer keyboard, a MIDI device, or both at once. | Agreed |
| ST-2 | The app lists connected MIDI input devices, lets the user pick one, shows whether it is connected and receiving, and reconnects by itself when the device is unplugged and plugged back in. | Agreed |
| ST-3 | **Keyboard mapping**: each drum can be bound to any key. Binding a key that is already used swaps the two. | Agreed |
| ST-4 | **MIDI mapping**: each drum can be bound to one or more MIDI notes. | Agreed |
| ST-5 | **Learn**: the user clicks Learn next to a drum and hits the pad or key; the app binds what it received. | Agreed |
| ST-6 | Built-in mapping presets for General MIDI, Roland, Yamaha and Alesis kits, and the user can save and name their own presets. The app remembers a preset per MIDI device and switches to it when that device is connected, so moving between a Roland and a Yamaha kit needs no re-mapping. | Agreed |
| ST-7 | The drums the chart shows and the mapping supports in version 1: kick, snare, snare rim shot, cross-stick, hi-hat closed, hi-hat open, hi-hat pedal (foot "chick"), three toms, crash (bow and edge), ride (bow, edge and bell). | Agreed |
| ST-7a | Two kick triggers (a double pedal) can both be mapped to kick. | Agreed |
| ST-7b | Not in version 1: half-open hi-hat from the pedal's position; second crash, splash, china and percussion as their own chart positions. Such notes in an imported file are mapped to the nearest supported drum or ignored, as the user chooses (CA-10). | Agreed |
| ST-8 | A kit picture and a level meter show each incoming hit and its velocity, so the user can test the mapping without starting a song. | Agreed |
| ST-9 | **Timing calibration**: the user plays along with a few clicks and the app measures the combined input and audio delay, then corrects grading by that amount. The value can also be typed in. It is measured and stored separately for each sound setup (module or app) and output device, because the delays differ. | Agreed |

## Audio output

| ID | Requirement | State |
| --- | --- | --- |
| ST-11 | The user chooses the audio output device and can test it. | Agreed |
| ST-12 | Separate volumes for backing, song drums, the user's own hits, and the metronome. | Agreed |
| ST-13 | **Where my drums sound**, remembered per device. *Module*: the kit's own module makes the sound of the user's hits and the app stays silent for them. *App*: the app plays a drum sound for every hit. In both cases the app still plays backing, metronome and (if on) the song's guide drums. | Agreed |
| ST-13a | In *Module* setup the user is responsible for hearing the app's audio (backing, click, guide drums) together with the module, for example through the module's audio input. The app only needs the output-device choice and the volumes. | Agreed |
| ST-14 | The user can choose the metronome sound and the drum-kit sound used for song drums and their own hits. | Agreed |

Leaving the settings returns to where they were opened from: the song on the practice screen,
or else the catalog.

## Display

| ID | Requirement | State |
| --- | --- | --- |
| ST-15 | Dark and light themes, and "follow the system". | Agreed |
| ST-16 | The window can be resized freely and set to common fixed sizes, and can go full screen. The app remembers its size and position. | Agreed |
| ST-17 | **Interface scale** (75% to 200%) changes the size of buttons and text. **Notation scale** changes the size of the staff and notes independently. Together with bars per line these are how the user makes the chart readable from behind the kit; there is no separate distance mode. | Agreed |
| ST-17a | **Window scale**: everything is designed for a 1920x1280 window. In a smaller window the interface and the notation shrink by themselves, in a bigger one they grow, by the smaller of the width and height ratios. The two scales of ST-17 multiply this. | Agreed |
| ST-18 | **Bars per line** (1 to 8). | Agreed |
| ST-19 | Notation style: full notation or heads only (see PR-7). | Agreed |

## Library, shortcuts and the rest

| ID | Requirement | State |
| --- | --- | --- |
| ST-22 | The user can see and change where the library and history are stored, back them up to a file, and restore from one. | Agreed |
| ST-23 | Every transport and practice action has a fixed keyboard shortcut, listed on one page. Shortcuts never clash with keys bound to drums. They cannot be customised in version 1. | Agreed |
| ST-25 | "Reset to defaults" per page. | Agreed |
