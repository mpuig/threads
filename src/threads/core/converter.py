"""Convert Claude Code session JSONL to markdown format."""

import json
from pathlib import Path
from typing import Any

from .session import SessionMessage, get_session_metadata, parse_session


def format_content_block(block: dict[str, Any]) -> str:
    """Format a single content block from an assistant message."""
    block_type = block.get("type")

    if block_type == "text":
        text = block.get("text", "")
        return str(text) if text else ""

    if block_type == "tool_use":
        name = block.get("name", "unknown")
        input_data = block.get("input", {})
        input_json = json.dumps(input_data, indent=2)
        return f"\n**Tool**: `{name}`\n```json\n{input_json}\n```\n"

    if block_type == "tool_result":
        content = block.get("content", "")
        if isinstance(content, list):
            content = "\n".join(
                c.get("text", str(c)) if isinstance(c, dict) else str(c) for c in content
            )
        return f"\n**Result**:\n```\n{content}\n```\n"

    if block_type == "thinking":
        return ""

    return ""


def format_message_content(content: str | list[Any]) -> str:
    """Format message content, handling both string and list formats."""
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                formatted = format_content_block(block)
                if formatted:
                    parts.append(formatted)
            else:
                parts.append(str(block))
        return "\n".join(parts)

    return str(content)


def session_to_markdown(messages: list[SessionMessage], project_path: str) -> str:
    """Convert session messages to markdown format."""
    lines = [
        "# Claude Code Session",
        "",
        f"**Project**: `{project_path}`",
    ]

    if messages:
        lines.append(f"**Date**: {messages[0].timestamp[:10]}")
        lines.append(f"**Messages**: {len(messages)}")

    lines.extend(["", "---", ""])

    for msg in messages:
        if msg.type == "user":
            lines.extend(["## User", ""])
            content = format_message_content(msg.content)
            lines.extend([content, ""])

        elif msg.type == "assistant":
            lines.extend(["## Assistant", ""])
            content = format_message_content(msg.content)
            if content.strip():
                lines.extend([content, ""])

    return "\n".join(lines)


def convert_session_file(session_path: Path) -> tuple[str, dict[str, Any]]:
    """Convert a session JSONL file to markdown.

    Returns:
        Tuple of (markdown_content, metadata)
    """
    messages = list(parse_session(session_path))
    metadata = get_session_metadata(session_path)

    project_path = str(metadata.get("project_path", str(session_path.parent)))
    markdown = session_to_markdown(messages, project_path)

    return markdown, metadata
