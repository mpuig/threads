"""Tests for session JSONL parsing."""

import json
import tempfile
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest

from threads.core.session import (
    _find_project_by_session_cwd,
    extract_tool_uses,
    get_project_id,
    get_session_metadata,
    parse_session,
)


@pytest.fixture  # type: ignore[misc]
def temp_session_file() -> Generator[Path, None, None]:
    """Create a temporary session JSONL file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
        # User message
        f.write(
            json.dumps(
                {
                    "type": "user",
                    "uuid": "msg-1",
                    "parentUuid": None,
                    "timestamp": "2025-01-01T10:00:00Z",
                    "sessionId": "session-123",
                    "cwd": "/test/project",
                    "message": {"role": "user", "content": "Hello"},
                }
            )
            + "\n"
        )
        # Assistant message
        f.write(
            json.dumps(
                {
                    "type": "assistant",
                    "uuid": "msg-2",
                    "parentUuid": "msg-1",
                    "timestamp": "2025-01-01T10:01:00Z",
                    "sessionId": "session-123",
                    "cwd": "/test/project",
                    "message": {
                        "role": "assistant",
                        "content": [{"type": "text", "text": "Hi there!"}],
                    },
                }
            )
            + "\n"
        )
        # File history snapshot (should be skipped)
        f.write(
            json.dumps(
                {
                    "type": "file-history-snapshot",
                    "messageId": "msg-3",
                }
            )
            + "\n"
        )
        f.flush()
        temp_path = Path(f.name)
    yield temp_path


class TestGetProjectId:
    """Tests for project ID generation."""

    def test_converts_slashes_to_dashes(self) -> None:
        result = get_project_id(Path("/Users/test/code/myproject"))
        assert result == "-Users-test-code-myproject"

    def test_handles_current_directory(self) -> None:
        result = get_project_id()
        assert "/" not in result


class TestFindProjectBySessionCwd:
    """Tests for fallback project discovery."""

    def test_finds_project_by_cwd_in_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Set up mock .claude directory structure
        claude_dir = tmp_path / ".claude"
        projects_dir = claude_dir / "projects"
        project_dir = projects_dir / "some-random-project-id"
        project_dir.mkdir(parents=True)

        # Create a session file with cwd pointing to target
        target_cwd = Path("/my/target/project")
        session_file = project_dir / "session-123.jsonl"
        session_file.write_text(
            json.dumps({"type": "user", "cwd": str(target_cwd), "message": {"content": "test"}})
        )

        # Patch get_claude_dir to use our temp directory
        monkeypatch.setattr("threads.core.session.get_claude_dir", lambda: claude_dir)

        result = _find_project_by_session_cwd(target_cwd)
        assert result == project_dir

    def test_returns_none_when_no_match(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        claude_dir = tmp_path / ".claude"
        projects_dir = claude_dir / "projects"
        project_dir = projects_dir / "other-project"
        project_dir.mkdir(parents=True)

        session_file = project_dir / "session.jsonl"
        session_file.write_text(
            json.dumps({"type": "user", "cwd": "/different/path", "message": {"content": "test"}})
        )

        monkeypatch.setattr("threads.core.session.get_claude_dir", lambda: claude_dir)

        result = _find_project_by_session_cwd(Path("/my/target/project"))
        assert result is None

    def test_returns_none_when_projects_dir_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        claude_dir = tmp_path / ".claude"
        # Don't create projects directory

        monkeypatch.setattr("threads.core.session.get_claude_dir", lambda: claude_dir)

        result = _find_project_by_session_cwd(Path("/any/path"))
        assert result is None


class TestExtractToolUses:
    """Tests for tool use extraction."""

    def test_extracts_tool_use(self) -> None:
        data = {
            "message": {
                "content": [
                    {"type": "text", "text": "Let me read that file"},
                    {
                        "type": "tool_use",
                        "name": "Read",
                        "input": {"file_path": "/test.py"},
                    },
                ]
            }
        }
        tools = extract_tool_uses(data)
        assert len(tools) == 1
        assert tools[0]["name"] == "Read"
        assert tools[0]["input"]["file_path"] == "/test.py"

    def test_handles_no_tools(self) -> None:
        data = {"message": {"content": "Just text"}}
        tools = extract_tool_uses(data)
        assert tools == []

    def test_handles_missing_message(self) -> None:
        data: dict[str, Any] = {}
        tools = extract_tool_uses(data)
        assert tools == []


class TestParseSession:
    """Tests for session JSONL parsing."""

    def test_parses_user_and_assistant_messages(self, temp_session_file: Path) -> None:
        messages = list(parse_session(temp_session_file))
        assert len(messages) == 2  # Should skip file-history-snapshot

    def test_parses_user_message(self, temp_session_file: Path) -> None:
        messages = list(parse_session(temp_session_file))
        user_msg = messages[0]

        assert user_msg.type == "user"
        assert user_msg.uuid == "msg-1"
        assert user_msg.content == "Hello"
        assert user_msg.session_id == "session-123"

    def test_parses_assistant_message(self, temp_session_file: Path) -> None:
        messages = list(parse_session(temp_session_file))
        assistant_msg = messages[1]

        assert assistant_msg.type == "assistant"
        assert assistant_msg.uuid == "msg-2"
        assert assistant_msg.parent_uuid == "msg-1"

    def test_handles_empty_file(self) -> None:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
            pass  # Empty file

        messages = list(parse_session(Path(f.name)))
        assert messages == []

    def test_handles_invalid_json_lines(self) -> None:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
            f.write("invalid json\n")
            f.write(
                json.dumps(
                    {
                        "type": "user",
                        "uuid": "1",
                        "timestamp": "2025-01-01T10:00:00Z",
                        "sessionId": "s1",
                        "cwd": "/test",
                        "message": {"content": "Valid"},
                    }
                )
                + "\n"
            )

        messages = list(parse_session(Path(f.name)))
        assert len(messages) == 1


class TestGetSessionMetadata:
    """Tests for session metadata extraction."""

    def test_extracts_metadata(self, temp_session_file: Path) -> None:
        metadata = get_session_metadata(temp_session_file)

        assert metadata["session_id"] == "session-123"
        assert metadata["project_path"] == "/test/project"
        assert metadata["start_time"] == "2025-01-01T10:00:00Z"
        assert metadata["end_time"] == "2025-01-01T10:01:00Z"
        assert metadata["message_count"] == 2

    def test_empty_file_returns_empty_dict(self) -> None:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
            pass

        metadata = get_session_metadata(Path(f.name))
        assert metadata == {}
