# AGENTS.md

## Code style

Read [code-style.md](code-style.md) before writing, editing or reviewing any Python code, and
follow it in both `src/` and `tests/`. Its "Core rules" override the rest of the file.

## Layout

- `src/`: application code
- `tests/`: pytest tests

## Commands

- Run the app: `uv run my-drum-tutor`
- Test: `uv run pytest`
- Lint: `uv run ruff check`
- Format: `uv run ruff format`
