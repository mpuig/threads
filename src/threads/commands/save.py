"""th save - Save session as GitHub Gist command."""

import contextlib
import uuid
from datetime import datetime, timezone
from pathlib import Path

import click

from ..core.config import ThreadRecord, load_config, save_thread_record
from ..core.converter import convert_session_file
from ..core.gist import GistClient
from ..core.sanitizer import SanitizeConfig, sanitize_content
from ..core.session import find_current_session
from ..utils.output import console, print_error, print_info, print_success, print_warning


def generate_default_name() -> str:
    """Generate a default thread name based on timestamp."""
    now = datetime.now(timezone.utc)
    return now.strftime("session-%Y%m%d-%H%M")


@click.command("save")
@click.option("--name", "-n", default=None, help="Thread name (default: auto-generated)")
@click.option("--description", "-d", default="", help="Thread description")
@click.option("--public", is_flag=True, default=False, help="Make gist public (default: secret)")
@click.option(
    "--no-sanitize",
    is_flag=True,
    default=False,
    help="Disable secret sanitization (not recommended)",
)
def save(name: str | None, description: str, public: bool, no_sanitize: bool) -> None:
    """Save current session as a new GitHub Gist.

    Converts the current Claude Code session JSONL to markdown
    and creates a new GitHub Gist. By default, sensitive data like
    API keys and tokens are automatically redacted.

    Examples:
        th save --name "feature-auth"
        th save -n "bugfix" -d "Fixed login redirect issue"
        th save --public
        th save --no-sanitize  # Skip secret redaction (use with caution)
    """
    try:
        session_path = find_current_session()
    except FileNotFoundError as e:
        print_error(f"No active session found: {e}")
        raise SystemExit(1) from None

    print_info(f"Found session: {session_path.name}")

    try:
        markdown, metadata = convert_session_file(session_path)
    except Exception as e:
        print_error(f"Failed to convert session: {e}")
        raise SystemExit(1) from None

    # Apply sanitization unless disabled
    config = load_config()
    sanitize_enabled = not no_sanitize
    if config.sanitize is not None:
        sanitize_enabled = sanitize_enabled and config.sanitize.enabled

    if sanitize_enabled:
        # Build sanitize config from settings
        sanitize_config = SanitizeConfig(enabled=True)
        if config.sanitize and config.sanitize.custom_patterns:
            sanitize_config.custom_patterns = [
                (p[0], p[1]) for p in config.sanitize.custom_patterns if len(p) >= 2
            ]

        original_len = len(markdown)
        markdown = sanitize_content(markdown, sanitize_config)
        if len(markdown) != original_len:
            print_info("Secrets sanitized from output")
    else:
        print_warning("Secret sanitization disabled - review content before sharing!")

    if name is None:
        name = generate_default_name()

    print_info(f"Creating gist '{name}'...")

    try:
        client = GistClient()
        thread_info = client.create_gist(
            name=name,
            content=markdown,
            description=description,
            public=public,
        )
    except Exception as e:
        print_error(f"Failed to create gist: {e}")
        raise SystemExit(1) from None

    record = ThreadRecord(
        id=str(uuid.uuid4())[:8],
        name=name,
        gist_id=thread_info.gist_id,
        gist_url=thread_info.url,
        created_at=thread_info.created_at,
        project_path=metadata.get("project_path", str(Path.cwd())),
    )

    with contextlib.suppress(Exception):
        save_thread_record(record)

    console.print()
    print_success("Thread saved!")
    console.print(f"  Name: [cyan]{name}[/cyan]")
    console.print(f"  Gist: [link={thread_info.url}]{thread_info.url}[/link]")
    console.print(f"  ID:   [dim]{thread_info.gist_id}[/dim]")
