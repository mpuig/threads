"""Configuration management for Threads."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

CONFIG_DIR = ".threads"
CONFIG_FILE = "config.json"
THREADS_FILE = "threads.json"


@dataclass
class SanitizeSettings:
    """Settings for secret sanitization."""

    enabled: bool = True
    custom_patterns: list[list[str]] | None = None  # List of [pattern, replacement] pairs


@dataclass
class ThreadConfig:
    """Local configuration for Threads."""

    default_public: bool = False
    gist_prefix: str = "claude-thread-"
    sanitize: SanitizeSettings | None = None


@dataclass
class ThreadRecord:
    """Record of a saved thread."""

    id: str
    name: str
    gist_id: str
    gist_url: str
    created_at: str
    project_path: str


def get_config_dir(project_path: Path | None = None) -> Path:
    """Get the .threads directory for the project."""
    if project_path is None:
        project_path = Path.cwd()
    return project_path / CONFIG_DIR


def ensure_config_dir(project_path: Path | None = None) -> Path:
    """Ensure the .threads directory exists."""
    config_dir = get_config_dir(project_path)
    config_dir.mkdir(exist_ok=True)
    return config_dir


def load_config(project_path: Path | None = None) -> ThreadConfig:
    """Load configuration from .threads/config.json."""
    config_file = get_config_dir(project_path) / CONFIG_FILE

    if not config_file.exists():
        return ThreadConfig()

    try:
        with open(config_file) as f:
            data = json.load(f)
            # Handle nested sanitize settings
            sanitize_data = data.pop("sanitize", None)
            if sanitize_data is not None:
                data["sanitize"] = SanitizeSettings(**sanitize_data)
            return ThreadConfig(**data)
    except (json.JSONDecodeError, TypeError):
        return ThreadConfig()


def save_config(config: ThreadConfig, project_path: Path | None = None) -> None:
    """Save configuration to .threads/config.json."""
    config_dir = ensure_config_dir(project_path)
    config_file = config_dir / CONFIG_FILE

    data = asdict(config)
    # Remove None values for cleaner JSON
    if data.get("sanitize") is None:
        del data["sanitize"]

    with open(config_file, "w") as f:
        json.dump(data, f, indent=2)


def load_thread_records(project_path: Path | None = None) -> list[ThreadRecord]:
    """Load thread records from .threads/threads.json."""
    threads_file = get_config_dir(project_path) / THREADS_FILE

    if not threads_file.exists():
        return []

    try:
        with open(threads_file) as f:
            data = json.load(f)
            return [ThreadRecord(**t) for t in data.get("threads", [])]
    except (json.JSONDecodeError, TypeError):
        return []


def save_thread_record(record: ThreadRecord, project_path: Path | None = None) -> None:
    """Save a thread record to .threads/threads.json.

    If a record with the same gist_id exists, it will be updated.
    """
    config_dir = ensure_config_dir(project_path)
    threads_file = config_dir / THREADS_FILE

    records = load_thread_records(project_path)

    # Check for existing record with same gist_id and update it
    existing_idx = next(
        (i for i, r in enumerate(records) if r.gist_id == record.gist_id),
        None,
    )
    if existing_idx is not None:
        records[existing_idx] = record
    else:
        records.append(record)

    with open(threads_file, "w") as f:
        json.dump({"threads": [asdict(r) for r in records]}, f, indent=2)


def get_recent_threads(project_path: Path | None = None, limit: int = 5) -> list[ThreadRecord]:
    """Get the most recent thread records."""
    records = load_thread_records(project_path)
    return sorted(records, key=lambda r: r.created_at, reverse=True)[:limit]
