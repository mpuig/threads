"""th save - Save session as GitHub Gist command."""

import contextlib
import uuid
from datetime import datetime, timezone
from pathlib import Path

import click

from ..core.config import ThreadRecord, save_thread_record
from ..core.converter import convert_session_file
from ..core.gist import GistClient
from ..core.session import find_current_session
from ..utils.output import console, print_error, print_info, print_success


def generate_default_name() -> str:
    """Generate a default thread name based on timestamp."""
    now = datetime.now(timezone.utc)
    return now.strftime("session-%Y%m%d-%H%M")


@click.command("save")
@click.option("--name", "-n", default=None, help="Thread name (default: auto-generated)")
@click.option("--description", "-d", default="", help="Thread description")
@click.option("--public", is_flag=True, default=False, help="Make gist public (default: secret)")
def save(name: str | None, description: str, public: bool) -> None:
    """Save current session as a new GitHub Gist.

    Converts the current Claude Code session JSONL to markdown
    and creates a new GitHub Gist.

    Examples:
        th save --name "feature-auth"
        th save -n "bugfix" -d "Fixed login redirect issue"
        th save --public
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
