"""Tests for session-to-markdown converter."""

from threads.core.converter import (
    format_content_block,
    format_message_content,
    session_to_markdown,
)
from threads.core.session import SessionMessage


class TestFormatContentBlock:
    """Tests for format_content_block function."""

    def test_text_block(self) -> None:
        block = {"type": "text", "text": "Hello world"}
        assert format_content_block(block) == "Hello world"

    def test_text_block_empty(self) -> None:
        block = {"type": "text", "text": ""}
        assert format_content_block(block) == ""

    def test_text_block_missing_text(self) -> None:
        block = {"type": "text"}
        assert format_content_block(block) == ""

    def test_tool_use_block(self) -> None:
        block = {
            "type": "tool_use",
            "name": "Read",
            "input": {"file_path": "/test.py"},
        }
        result = format_content_block(block)
        assert "**Tool**: `Read`" in result
        assert '"file_path": "/test.py"' in result
        # Language detected from file extension for Read tool
        assert "```" in result

    def test_tool_result_block(self) -> None:
        block = {"type": "tool_result", "content": "File contents here"}
        result = format_content_block(block)
        assert "**Result**:" in result
        assert "File contents here" in result

    def test_tool_result_block_list_content(self) -> None:
        block = {
            "type": "tool_result",
            "content": [{"text": "line1"}, {"text": "line2"}],
        }
        result = format_content_block(block)
        assert "line1" in result
        assert "line2" in result

    def test_thinking_block_returns_empty(self) -> None:
        block = {"type": "thinking", "thinking": "internal reasoning"}
        assert format_content_block(block) == ""

    def test_unknown_block_type(self) -> None:
        block = {"type": "unknown", "data": "something"}
        assert format_content_block(block) == ""


class TestFormatMessageContent:
    """Tests for format_message_content function."""

    def test_string_content(self) -> None:
        assert format_message_content("Hello") == "Hello"

    def test_list_with_text_blocks(self) -> None:
        content = [
            {"type": "text", "text": "First"},
            {"type": "text", "text": "Second"},
        ]
        result = format_message_content(content)
        assert "First" in result
        assert "Second" in result

    def test_list_with_mixed_blocks(self) -> None:
        content = [
            {"type": "text", "text": "Intro"},
            {"type": "thinking", "thinking": "hidden"},
            {"type": "text", "text": "Conclusion"},
        ]
        result = format_message_content(content)
        assert "Intro" in result
        assert "Conclusion" in result
        assert "hidden" not in result

    def test_empty_list(self) -> None:
        assert format_message_content([]) == ""


class TestSessionToMarkdown:
    """Tests for session_to_markdown function."""

    def test_empty_messages(self) -> None:
        result = session_to_markdown([], "/project/path")
        assert "# Claude Code Session" in result
        assert "`/project/path`" in result

    def test_user_message(self) -> None:
        messages = [
            SessionMessage(
                type="user",
                uuid="123",
                parent_uuid=None,
                timestamp="2025-01-01T10:00:00Z",
                content="Hello Claude",
                session_id="sess-1",
                cwd="/project",
                tool_uses=[],
            )
        ]
        result = session_to_markdown(messages, "/project")
        assert "## User" in result
        assert "Hello Claude" in result
        assert "**Date**: 2025-01-01" in result

    def test_assistant_message(self) -> None:
        messages = [
            SessionMessage(
                type="assistant",
                uuid="456",
                parent_uuid="123",
                timestamp="2025-01-01T10:00:00Z",
                content="Hi there!",
                session_id="sess-1",
                cwd="/project",
                tool_uses=[],
            )
        ]
        result = session_to_markdown(messages, "/project")
        assert "## Assistant" in result
        assert "Hi there!" in result

    def test_conversation_flow(self) -> None:
        messages = [
            SessionMessage(
                type="user",
                uuid="1",
                parent_uuid=None,
                timestamp="2025-01-01T10:00:00Z",
                content="Question",
                session_id="sess-1",
                cwd="/project",
                tool_uses=[],
            ),
            SessionMessage(
                type="assistant",
                uuid="2",
                parent_uuid="1",
                timestamp="2025-01-01T10:01:00Z",
                content="Answer",
                session_id="sess-1",
                cwd="/project",
                tool_uses=[],
            ),
        ]
        result = session_to_markdown(messages, "/project")
        assert result.index("## User") < result.index("## Assistant")
        assert "**Messages**: 2" in result
