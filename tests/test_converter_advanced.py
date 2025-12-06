"""Advanced tests for converter with new tag handling."""

from threads.core.converter import (
    detect_language,
    format_artifact,
    format_code_block,
    format_collapsible,
    format_timestamp,
    format_user_content,
    session_to_markdown,
    should_collapse,
)
from threads.core.session import SessionMessage


class TestFormatUserContent:
    """Tests for format_user_content function."""

    def test_simple_text(self) -> None:
        assert format_user_content("Hello") == "Hello"

    def test_command_tags(self) -> None:
        content = (
            "<command-name>ls -la</command-name>"
            "<command-message>Listing files</command-message>"
            "<local-command-stdout>file1.txt\nfile2.txt</local-command-stdout>"
        )
        result = format_user_content(content)
        assert "**Command**: `ls -la`" in result
        assert "Listing files" in result
        assert "**Output**:" in result
        assert "file1.txt" in result

    def test_model_change(self) -> None:
        content = (
            "<command-name>/model</command-name>"
            "<local-command-stdout>Set model to claude-3-5-sonnet per user request</local-command-stdout>"
        )
        result = format_user_content(content)
        assert "### 🔄 Model Changed" in result
        assert "Set model to claude-3-5-sonnet" in result
        assert "**Command**" not in result

    def test_no_content_stdout(self) -> None:
        content = (
            "<command-name>rm file.txt</command-name>"
            "<local-command-stdout>(no content)</local-command-stdout>"
        )
        result = format_user_content(content)
        assert "**Command**: `rm file.txt`" in result
        assert "**Output**" not in result


class TestSessionToMarkdownAdvanced:
    """Tests for session_to_markdown with new message types."""

    def test_summary_message(self) -> None:
        messages = [
            SessionMessage(
                type="summary",
                uuid="1",
                parent_uuid=None,
                timestamp="2025-01-01T10:00:00Z",
                content="Session started",
                session_id="sess-1",
                cwd="/project",
                tool_uses=[],
            )
        ]
        result = session_to_markdown(messages, "/project")
        assert "## Session started" in result

    def test_user_header_format(self) -> None:
        messages = [
            SessionMessage(
                type="user",
                uuid="1",
                parent_uuid=None,
                timestamp="2025-01-05T14:30:00Z",
                content="Hello",
                session_id="sess-1",
                cwd="/project",
                tool_uses=[],
            )
        ]
        result = session_to_markdown(messages, "/project")
        assert "## User" in result

    def test_assistant_header_format(self) -> None:
        messages = [
            SessionMessage(
                type="assistant",
                uuid="1",
                parent_uuid=None,
                timestamp="2025-06-15T09:45:00Z",
                content="Hi there",
                session_id="sess-1",
                cwd="/project",
                tool_uses=[],
            )
        ]
        result = session_to_markdown(messages, "/project")
        assert "## Assistant" in result


class TestDetectLanguage:
    """Tests for language detection."""

    def test_python_extension(self) -> None:
        assert detect_language(filename="test.py") == "python"

    def test_typescript_extension(self) -> None:
        assert detect_language(filename="app.ts") == "typescript"

    def test_tsx_extension(self) -> None:
        assert detect_language(filename="Component.tsx") == "tsx"

    def test_dockerfile(self) -> None:
        assert detect_language(filename="Dockerfile") == "dockerfile"
        assert detect_language(filename="Dockerfile.prod") == "dockerfile"

    def test_mime_type_react(self) -> None:
        assert detect_language(mime_type="application/vnd.ant.react") == "jsx"

    def test_unknown_returns_empty(self) -> None:
        assert detect_language(filename="unknown.xyz") == ""

    def test_mime_takes_precedence(self) -> None:
        result = detect_language(filename="test.py", mime_type="text/html")
        assert result == "html"


class TestFormatCodeBlock:
    """Tests for code block formatting."""

    def test_basic_code_block(self) -> None:
        result = format_code_block("print('hello')", "python")
        assert result == "```python\nprint('hello')\n```"

    def test_five_backtick_fence_when_content_has_triple(self) -> None:
        content = "```python\ncode\n```"
        result = format_code_block(content, "markdown")
        assert result.startswith("`````")
        assert result.endswith("`````")

    def test_forced_five_backtick(self) -> None:
        result = format_code_block("simple", "text", use_fence5=True)
        assert result.startswith("`````")


class TestFormatCollapsible:
    """Tests for collapsible sections."""

    def test_basic_collapsible(self) -> None:
        result = format_collapsible("content here", "Click to expand")
        assert "<details>" in result
        assert "<summary>Click to expand</summary>" in result
        assert "content here" in result
        assert "</details>" in result

    def test_collapsible_uses_five_backticks(self) -> None:
        result = format_collapsible("code", "Summary", "python")
        assert "`````python" in result


class TestShouldCollapse:
    """Tests for collapse threshold."""

    def test_short_content_no_collapse(self) -> None:
        content = "line1\nline2\nline3"
        assert not should_collapse(content)

    def test_long_content_collapses(self) -> None:
        content = "\n".join([f"line{i}" for i in range(100)])
        assert should_collapse(content)


class TestFormatTimestamp:
    """Tests for timestamp formatting."""

    def test_full_iso_timestamp(self) -> None:
        assert format_timestamp("2025-01-05T14:30:00Z") == "2025-01-05 14:30"

    def test_empty_timestamp(self) -> None:
        assert format_timestamp("") == ""

    def test_date_only(self) -> None:
        assert format_timestamp("2025-01-05") == "2025-01-05"


class TestFormatArtifact:
    """Tests for artifact tag handling."""

    def test_basic_artifact(self) -> None:
        text = '<antArtifact title="MyComponent" type="application/vnd.ant.react">const App = () => <div>Hello</div></antArtifact>'
        result = format_artifact(text)
        assert "#### Artifact: MyComponent" in result
        assert "const App = () => <div>Hello</div>" in result
        assert "`````jsx" in result

    def test_artifact_with_language_attr(self) -> None:
        text = '<antArtifact title="Script" language="python">print("hi")</antArtifact>'
        result = format_artifact(text)
        assert "`````python" in result

    def test_no_artifact_passthrough(self) -> None:
        text = "Just regular text"
        assert format_artifact(text) == text

    def test_multiple_artifacts(self) -> None:
        text = '<antArtifact title="A">code1</antArtifact> text <antArtifact title="B">code2</antArtifact>'
        result = format_artifact(text)
        assert "Artifact: A" in result
        assert "Artifact: B" in result
        assert "code1" in result
        assert "code2" in result
