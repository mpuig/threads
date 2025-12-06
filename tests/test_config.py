"""Tests for configuration management."""

import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest

from threads.core.config import (
    ThreadConfig,
    ThreadRecord,
    get_recent_threads,
    load_config,
    load_thread_records,
    save_config,
    save_thread_record,
)


@pytest.fixture  # type: ignore[misc]
def temp_project() -> Generator[Path, None, None]:
    """Create a temporary project directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


class TestThreadConfig:
    """Tests for ThreadConfig operations."""

    def test_default_config(self) -> None:
        config = ThreadConfig()
        assert config.default_public is False
        assert config.gist_prefix == "claude-thread-"

    def test_save_and_load_config(self, temp_project: Path) -> None:
        config = ThreadConfig(default_public=True, gist_prefix="custom-")
        save_config(config, temp_project)

        loaded = load_config(temp_project)
        assert loaded.default_public is True
        assert loaded.gist_prefix == "custom-"

    def test_load_missing_config_returns_default(self, temp_project: Path) -> None:
        config = load_config(temp_project)
        assert config.default_public is False

    def test_load_corrupt_config_returns_default(self, temp_project: Path) -> None:
        config_dir = temp_project / ".threads"
        config_dir.mkdir()
        (config_dir / "config.json").write_text("invalid json{")

        config = load_config(temp_project)
        assert config.default_public is False


class TestThreadRecords:
    """Tests for thread record operations."""

    def test_save_and_load_record(self, temp_project: Path) -> None:
        record = ThreadRecord(
            id="abc123",
            name="test-thread",
            gist_id="gist-456",
            gist_url="https://gist.github.com/user/gist-456",
            created_at="2025-01-01T10:00:00Z",
            project_path=str(temp_project),
        )
        save_thread_record(record, temp_project)

        records = load_thread_records(temp_project)
        assert len(records) == 1
        assert records[0].name == "test-thread"
        assert records[0].gist_id == "gist-456"

    def test_load_empty_records(self, temp_project: Path) -> None:
        records = load_thread_records(temp_project)
        assert records == []

    def test_duplicate_gist_id_updates_existing(self, temp_project: Path) -> None:
        record1 = ThreadRecord(
            id="abc123",
            name="first-name",
            gist_id="same-gist-id",
            gist_url="https://gist.github.com/user/same-gist-id",
            created_at="2025-01-01T10:00:00Z",
            project_path=str(temp_project),
        )
        record2 = ThreadRecord(
            id="def456",
            name="updated-name",
            gist_id="same-gist-id",  # Same gist_id
            gist_url="https://gist.github.com/user/same-gist-id",
            created_at="2025-01-01T11:00:00Z",
            project_path=str(temp_project),
        )

        save_thread_record(record1, temp_project)
        save_thread_record(record2, temp_project)

        records = load_thread_records(temp_project)
        assert len(records) == 1  # Should not duplicate
        assert records[0].name == "updated-name"  # Should be updated

    def test_different_gist_ids_append(self, temp_project: Path) -> None:
        record1 = ThreadRecord(
            id="abc123",
            name="first",
            gist_id="gist-1",
            gist_url="https://gist.github.com/user/gist-1",
            created_at="2025-01-01T10:00:00Z",
            project_path=str(temp_project),
        )
        record2 = ThreadRecord(
            id="def456",
            name="second",
            gist_id="gist-2",  # Different gist_id
            gist_url="https://gist.github.com/user/gist-2",
            created_at="2025-01-01T11:00:00Z",
            project_path=str(temp_project),
        )

        save_thread_record(record1, temp_project)
        save_thread_record(record2, temp_project)

        records = load_thread_records(temp_project)
        assert len(records) == 2

    def test_get_recent_threads(self, temp_project: Path) -> None:
        for i in range(5):
            record = ThreadRecord(
                id=f"id-{i}",
                name=f"thread-{i}",
                gist_id=f"gist-{i}",
                gist_url=f"https://gist.github.com/user/gist-{i}",
                created_at=f"2025-01-0{i + 1}T10:00:00Z",
                project_path=str(temp_project),
            )
            save_thread_record(record, temp_project)

        recent = get_recent_threads(temp_project, limit=3)
        assert len(recent) == 3
        # Most recent first (2025-01-05)
        assert recent[0].name == "thread-4"

    def test_load_corrupt_records_returns_empty(self, temp_project: Path) -> None:
        config_dir = temp_project / ".threads"
        config_dir.mkdir()
        (config_dir / "threads.json").write_text("not valid json")

        records = load_thread_records(temp_project)
        assert records == []
