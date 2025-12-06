"""th open - Load thread from GitHub Gist command."""

import click

from ..core.gist import GistClient
from ..utils.output import console, print_error


@click.command("open")
@click.argument("gist_id")
def open_thread(gist_id: str) -> None:
    """Load a thread from GitHub Gist into context.

    GIST_ID can be either:
    - A gist ID (e.g., abc123def)
    - A full gist URL (e.g., https://gist.github.com/user/abc123def)

    The thread content will be output for Claude to ingest.

    Examples:
        th open abc123def
        th open https://gist.github.com/mpuig/abc123def
    """
    try:
        client = GistClient()
        content, info = client.get_thread_content(gist_id)
    except Exception as e:
        print_error(f"Failed to load thread: {e}")
        raise SystemExit(1) from None

    console.print(f"## Loaded Thread: [cyan]{info.name}[/cyan]")
    console.print(f"[dim]Created: {info.created_at[:10]} | {info.url}[/dim]")
    console.print()
    console.print("---")
    console.print()

    console.print(content)
