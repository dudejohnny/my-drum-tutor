# My Drum Tutor

A desktop app for practising drums with a computer keyboard or an electronic kit: drum notation
with a moving playhead, timing and dynamics grading, loops, a speed trainer, free play, history,
MIDI import and your own audio as backing. Everything stays on this computer.

## Why

I am sick of rythem apps with colors and moving notes either in 2D or 3D,
not to mention lack of support in importing midi files you want to practice.

## Run

```
uv run my-drum-tutor
```

On the first start the built-in pieces are written into `~/My Drum Tutor`. Set
`MY_DRUM_TUTOR_HOME` to another folder to try the app without touching it.

The drum keys are shown under the chart and can be changed in Settings, Input & mapping.
All shortcuts are listed in Settings, Shortcuts. Calibrate the timing there before you trust the
scores.

## Develop

```
uv run pytest
uv run ruff check
uv run ruff format --check
uv run python -m src.benchmark
```

The tests run offscreen with a stepped, silent audio output and a temporary library. The
benchmark does the same for start-up and frame times, then measures callback gaps on the real
audio output while sending silence.

The design is in [docs/hld.md](docs/hld.md) and [docs/lld.md](docs/lld.md); what meets each
requirement, and what is not verified, is in [docs/coverage.md](docs/coverage.md).
