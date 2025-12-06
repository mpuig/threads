# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Threads is a Claude Code plugin that saves sessions as GitHub Gists. It converts Claude Code's JSONL session files to markdown and persists them via the GitHub API.

## Commands

```bash
# Install dependencies
uv sync

# Run CLI
uv run th --help
uv run th save --name "my-session"
uv run th list
uv run th open <gist-id>

# Linting and formatting
uv run ruff check --fix src/
uv run ruff format src/

# Type checking
uv run mypy src/threads/

# Run tests
uv run pytest
uv run pytest tests/test_session.py -v  # single file

# Pre-commit (runs ruff + mypy)
uv run pre-commit run --all-files
```

## Architecture

```
src/threads/
├── cli.py              # Click CLI entry point, registers all commands
├── commands/           # CLI command implementations
│   ├── prime.py        # Context injection (runs on SessionStart hook)
│   ├── save.py         # Convert session JSONL → markdown → gist
│   ├── list.py         # Query gists with [Claude Thread] prefix
│   └── open.py         # Fetch gist and output for Claude ingestion
├── core/               # Business logic
│   ├── session.py      # Find/parse Claude session JSONL files from ~/.claude/projects/
│   ├── converter.py    # JSONL → markdown conversion
│   ├── gist.py         # GitHub Gist API client (uses gh CLI or GITHUB_TOKEN)
│   └── config.py       # Local .threads/ config management
└── utils/
    └── output.py       # Rich terminal output helpers
```

**Key flow**: `session.py` finds JSONL → `converter.py` transforms to markdown → `gist.py` persists to GitHub

## Code Style

- Python 3.10+, strict mypy typing enabled
- Ruff for linting/formatting (line length: 100)
- All functions require return type annotations
- Use `dict[str, Any]` for JSON data, avoid bare `dict`
