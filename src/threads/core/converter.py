"""Convert Claude Code session JSONL to markdown format."""

import json
import re
from pathlib import Path
from typing import Any

from .session import SessionMessage, get_session_metadata, parse_session

# Language detection mapping for artifacts and tool results
LANGUAGE_MAP: dict[str, str] = {
    # MIME types
    "application/vnd.ant.react": "jsx",
    "application/vnd.ant.code": "python",
    "text/html": "html",
    "text/css": "css",
    "text/javascript": "javascript",
    "application/json": "json",
    "text/markdown": "markdown",
    "text/x-python": "python",
    "text/x-typescript": "typescript",
    # File extensions
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".jsx": "jsx",
    ".html": "html",
    ".css": "css",
    ".json": "json",
    ".md": "markdown",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "zsh",
    ".sql": "sql",
    ".rs": "rust",
    ".go": "go",
    ".java": "java",
    ".rb": "ruby",
    ".php": "php",
    ".c": "c",
    ".cpp": "cpp",
    ".h": "c",
    ".hpp": "cpp",
    ".swift": "swift",
    ".kt": "kotlin",
    ".scala": "scala",
    ".r": "r",
    ".toml": "toml",
    ".xml": "xml",
    ".graphql": "graphql",
    ".proto": "protobuf",
    ".dockerfile": "dockerfile",
    ".tf": "hcl",
}

# Threshold for collapsible content (lines)
COLLAPSE_THRESHOLD = 50


def detect_language(filename: str | None = None, mime_type: str | None = None) -> str:
    """Detect language for syntax highlighting."""
    if mime_type and mime_type in LANGUAGE_MAP:
        return LANGUAGE_MAP[mime_type]

    if filename:
        # Try extension
        ext = Path(filename).suffix.lower()
        if ext in LANGUAGE_MAP:
            return LANGUAGE_MAP[ext]

        # Special filenames
        lower_name = filename.lower()
        if "dockerfile" in lower_name:
            return "dockerfile"
        if lower_name in ("makefile", "gnumakefile"):
            return "makefile"

    return ""


def format_code_block(content: str, language: str = "", use_fence5: bool = False) -> str:
    """Format content as a code block with appropriate fencing."""
    fence = "`````" if use_fence5 or "```" in content else "```"
    return f"{fence}{language}\n{content}\n{fence}"


def format_collapsible(content: str, summary: str, language: str = "") -> str:
    """Format content as a collapsible details block."""
    code_block = format_code_block(content, language, use_fence5=True)
    return f"<details>\n<summary>{summary}</summary>\n\n{code_block}\n</details>"


def should_collapse(content: str) -> bool:
    """Determine if content should be collapsed."""
    return content.count("\n") > COLLAPSE_THRESHOLD


def clean_ansi(text: str) -> str:
    """Remove ANSI color codes from text."""
    return re.sub(r"\x1b\[[\d;]*m", "", text)


def format_artifact(text: str) -> str:
    """Process and format artifact tags in text."""
    # Pattern for antArtifact tags
    pattern = r"<antArtifact\s+([^>]*)>(.*?)</antArtifact>"

    def replace_artifact(match: re.Match[str]) -> str:
        attrs_str = match.group(1)
        content = match.group(2).strip()

        # Parse attributes
        title = ""
        language = ""
        artifact_type = ""

        title_match = re.search(r'title="([^"]*)"', attrs_str)
        if title_match:
            title = title_match.group(1)

        type_match = re.search(r'type="([^"]*)"', attrs_str)
        if type_match:
            artifact_type = type_match.group(1)
            language = detect_language(mime_type=artifact_type)

        lang_match = re.search(r'language="([^"]*)"', attrs_str)
        if lang_match:
            language = lang_match.group(1)

        # Format output
        header = f"#### Artifact: {title}" if title else "#### Artifact"
        code_block = format_code_block(content, language, use_fence5=True)

        return f"\n{header}\n\n{code_block}\n"

    return re.sub(pattern, replace_artifact, text, flags=re.DOTALL)


def format_content_block(block: dict[str, Any]) -> str:
    """Format a single content block from an assistant message."""
    block_type = block.get("type")

    if block_type == "text":
        text = block.get("text", "")
        if not text:
            return ""
        # Process any artifact tags in the text
        return format_artifact(str(text))

    if block_type == "tool_use":
        name = block.get("name", "unknown")
        input_data = block.get("input", {})

        # Detect language for tool input
        language = "json"
        if name == "Read" and "file_path" in input_data:
            file_path = input_data.get("file_path", "")
            detected = detect_language(filename=file_path)
            if detected:
                language = detected

        input_json = json.dumps(input_data, indent=2)
        code_block = format_code_block(input_json, language)
        return f"\n**Tool**: `{name}`\n{code_block}\n"

    if block_type == "tool_result":
        content = block.get("content", "")

        if isinstance(content, list):
            content = "\n".join(
                c.get("text", str(c)) if isinstance(c, dict) else str(c) for c in content
            )

        content = str(content)

        # Try to detect language from content or context
        language = ""

        # Check if it looks like file content
        if content.startswith("     1→") or content.startswith("     1\t"):
            # Looks like numbered file output from Read tool
            language = ""  # Let it be plain

        # Collapse large results
        if should_collapse(content):
            line_count = content.count("\n") + 1
            return format_collapsible(content, f"Result ({line_count} lines)", language)

        code_block = format_code_block(content, language, use_fence5="```" in content)
        return f"\n**Result**:\n{code_block}\n"

    if block_type == "thinking":
        return ""

    return ""


def format_user_content(content: str | list[Any]) -> str:
    """Format user message content with specific tag handling."""
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    parts.append(block.get("text", ""))
            else:
                parts.append(str(block))
        text_content = "\n".join(parts)
    else:
        text_content = str(content)

    markdown_parts = []

    # Extract tags
    cmd_name = None
    cmd_msg = None
    stdout = None

    name_match = re.search(r"<command-name>(.*?)</command-name>", text_content, re.DOTALL)
    if name_match:
        cmd_name = name_match.group(1)

    msg_match = re.search(r"<command-message>(.*?)</command-message>", text_content, re.DOTALL)
    if msg_match:
        cmd_msg = msg_match.group(1)

    out_match = re.search(
        r"<local-command-stdout>(.*?)</local-command-stdout>", text_content, re.DOTALL
    )
    if out_match:
        stdout = out_match.group(1)

    # 1. Check for /model command special case
    if cmd_name == "/model" and stdout:
        clean_out = clean_ansi(stdout)
        if "Set model to" in clean_out:
            markdown_parts.append(f"### 🔄 Model Changed\n\n_{clean_out.strip()}_\n")
            return "\n".join(markdown_parts)

    # 2. Handle generic commands
    if cmd_name:
        markdown_parts.append(f"**Command**: `{cmd_name}`\n")
        if cmd_msg:
            markdown_parts.append(f"{cmd_msg}\n")

    # 3. Fallback for plain text
    if not cmd_name and not stdout:
        # Process any artifact tags
        processed = format_artifact(text_content)
        markdown_parts.append(processed)

    # 4. Handle stdout
    if stdout and stdout != "(no content)":
        clean_stdout = clean_ansi(stdout)
        if should_collapse(clean_stdout):
            line_count = clean_stdout.count("\n") + 1
            markdown_parts.append(format_collapsible(clean_stdout, f"Output ({line_count} lines)"))
        else:
            code_block = format_code_block(clean_stdout, use_fence5="```" in clean_stdout)
            markdown_parts.append(f"**Output**:\n{code_block}\n")

    return "\n".join(markdown_parts)


def format_message_content(content: str | list[Any]) -> str:
    """Format generic message content (mostly for assistant)."""
    if isinstance(content, str):
        return format_artifact(content)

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


def format_timestamp(timestamp: str) -> str:
    """Format ISO timestamp for display."""
    if not timestamp:
        return ""
    # Parse ISO format: 2025-01-05T10:30:00Z
    try:
        # Extract date and time parts
        date_part = timestamp[:10]  # 2025-01-05
        time_part = timestamp[11:16] if len(timestamp) > 16 else ""  # 10:30
        if time_part:
            return f"{date_part} {time_part}"
        return date_part
    except (IndexError, ValueError):
        return timestamp[:16] if len(timestamp) > 16 else timestamp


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
        if msg.type == "summary":
            lines.extend([f"## {msg.content}", ""])

        elif msg.type == "user":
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
