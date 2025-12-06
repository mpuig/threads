"""Session JSONL parser for Claude Code sessions."""

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SessionMessage:
    """Represents a single message in a Claude Code session."""

    type: str  # 'user', 'assistant', 'file-history-snapshot'
    uuid: str
    parent_uuid: str | None
    timestamp: str
    content: str | list[Any]
    session_id: str
    cwd: str
    tool_uses: list[dict[str, Any]] = field(default_factory=list)


def get_claude_dir() -> Path:
    """Get the Claude Code data directory."""
    return Path.home() / ".claude"


def get_project_id(cwd: Path | None = None) -> str:
    """Convert a path to Claude's project directory format.

    This uses the current known format (path with / replaced by -).
    Note: This is a heuristic based on observed Claude Code behavior.
    """
    if cwd is None:
        cwd = Path.cwd()
    return str(cwd).replace("/", "-")


def _find_project_by_session_cwd(target_cwd: Path) -> Path | None:
    """Fallback: scan project directories to find one matching the target cwd.

    This checks the actual session files to find a project whose sessions
    were created in the target directory, making it resilient to changes
    in Claude Code's project ID naming convention.
    """
    claude_dir = get_claude_dir()
    projects_dir = claude_dir / "projects"

    if not projects_dir.exists():
        return None

    target_str = str(target_cwd)

    for project_dir in projects_dir.iterdir():
        if not project_dir.is_dir():
            continue

        # Check session files in this project
        for session_file in project_dir.glob("*.jsonl"):
            if session_file.name.startswith("agent-"):
                continue

            # Read first line to check cwd
            try:
                with open(session_file) as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        data = json.loads(line)
                        session_cwd = data.get("cwd", "")
                        if session_cwd == target_str:
                            return project_dir
                        # Only check first valid line with cwd
                        if session_cwd:
                            break
            except (json.JSONDecodeError, OSError):
                continue

    return None


def find_project_dir(cwd: Path | None = None) -> Path:
    """Find the Claude project directory for the given working directory.

    Uses a two-phase approach:
    1. Fast path: Try the known project ID format (path with / replaced by -)
    2. Fallback: Scan project directories and match by session cwd field

    This makes the function resilient to potential changes in Claude Code's
    internal project ID naming convention.
    """
    if cwd is None:
        cwd = Path.cwd()

    claude_dir = get_claude_dir()

    # Fast path: try the known format
    project_id = get_project_id(cwd)
    project_dir = claude_dir / "projects" / project_id

    if project_dir.exists():
        return project_dir

    # Fallback: scan and match by session cwd
    matched_dir = _find_project_by_session_cwd(cwd)
    if matched_dir is not None:
        return matched_dir

    raise FileNotFoundError(f"No Claude project found for {cwd}")


def find_current_session(cwd: Path | None = None) -> Path:
    """Find the current (most recent) session JSONL file."""
    project_dir = find_project_dir(cwd)

    session_files = [f for f in project_dir.glob("*.jsonl") if not f.name.startswith("agent-")]

    if not session_files:
        raise FileNotFoundError("No session files found in project directory")

    return max(session_files, key=lambda f: f.stat().st_mtime)


def list_sessions(cwd: Path | None = None) -> list[Path]:
    """List all session files for the current project."""
    project_dir = find_project_dir(cwd)

    session_files = [f for f in project_dir.glob("*.jsonl") if not f.name.startswith("agent-")]

    return sorted(session_files, key=lambda f: f.stat().st_mtime, reverse=True)


def extract_tool_uses(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract tool use information from a message."""
    tool_uses: list[dict[str, Any]] = []
    content = data.get("message", {}).get("content", [])

    if isinstance(content, list):
        for block in content:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                tool_uses.append({"name": block.get("name"), "input": block.get("input", {})})

    return tool_uses


def parse_session(path: Path) -> Iterator[SessionMessage]:
    """Parse a session JSONL file into message objects."""
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            try:
                data: dict[str, Any] = json.loads(line)
            except json.JSONDecodeError:
                continue

            msg_type = data.get("type")
            if msg_type not in ("user", "assistant", "summary"):
                continue

            message_data: dict[str, Any] = data.get("message", {})
            content = message_data.get("content", "")

            # specialized handling for summary messages which store content in 'summary' field
            if msg_type == "summary":
                content = data.get("summary", "")

            yield SessionMessage(
                type=msg_type,
                uuid=data.get("uuid", ""),
                parent_uuid=data.get("parentUuid"),
                timestamp=data.get("timestamp", ""),
                content=content,
                session_id=data.get("sessionId", ""),
                cwd=data.get("cwd", ""),
                tool_uses=extract_tool_uses(data),
            )


def get_session_metadata(path: Path) -> dict[str, Any]:
    """Extract metadata from a session file."""
    messages = list(parse_session(path))

    if not messages:
        return {}

    first_msg = messages[0]

    return {
        "session_id": first_msg.session_id,
        "project_path": first_msg.cwd,
        "start_time": first_msg.timestamp,
        "end_time": messages[-1].timestamp if messages else first_msg.timestamp,
        "message_count": len(messages),
    }
