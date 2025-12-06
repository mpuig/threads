# Contributing to Threads

Thank you for your interest in contributing to Threads!

## Development Setup

```bash
# Clone the repository
git clone https://github.com/mpuig/threads
cd threads

# Install dependencies (requires uv)
uv sync

# Install pre-commit hooks
uv run pre-commit install
```

## Code Standards

### Python Version
- Minimum supported: Python 3.10+
- Use type hints for all function signatures

### Style
- **Formatter**: ruff (line length: 100)
- **Linter**: ruff with pycodestyle, pyflakes, isort, bugbear, and more
- **Type Checker**: mypy in strict mode

### Running Checks

```bash
# Lint and format
uv run ruff check --fix src/
uv run ruff format src/

# Type check
uv run mypy src/threads/

# Run tests
uv run pytest

# Run all pre-commit hooks
uv run pre-commit run --all-files
```

## Project Structure

```
src/threads/
├── cli.py           # Click CLI entry point
├── commands/        # CLI command implementations
│   ├── prime.py     # Context injection (SessionStart hook)
│   ├── save.py      # Save session to gist
│   ├── list.py      # List saved threads
│   └── open.py      # Load thread from gist
├── core/            # Business logic
│   ├── session.py   # Claude session JSONL parsing
│   ├── converter.py # JSONL → Markdown conversion
│   ├── gist.py      # GitHub Gist API client
│   └── config.py    # Local .threads/ config
└── utils/
    └── output.py    # Rich terminal output
```

## Testing

Tests are located in `tests/` and use pytest:

```bash
# Run all tests
uv run pytest

# Run specific test file
uv run pytest tests/test_converter.py -v

# Run with coverage
uv run pytest --cov=threads
```

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Ensure all checks pass (`uv run pre-commit run --all-files`)
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to your branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## Commit Messages

Use clear, descriptive commit messages:
- `Add support for filtering threads by date`
- `Fix duplicate record handling in config.py`
- `Update README with troubleshooting section`

## Questions?

Open an issue for bugs, feature requests, or questions.
