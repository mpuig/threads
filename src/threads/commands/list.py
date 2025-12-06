"""th list - List saved threads command."""

import json

import click

from ..core.gist import GistClient
from ..utils.output import console, print_error, print_info, print_thread_table


@click.command("list")
@click.option("--limit", "-l", default=10, type=int, help="Maximum number of threads to show")
@click.option("--filter", "-f", "filter_keyword", default=None, help="Filter threads by keyword")
@click.option("--json", "as_json", is_flag=True, default=False, help="Output as JSON")
def list_threads(limit: int, filter_keyword: str | None, as_json: bool) -> None:
    """List saved thread sessions from GitHub Gists.

    Shows all threads with the [Claude Thread] prefix.

    Examples:
        th list
        th list --limit 20
        th list --filter auth
        th list --json
    """
    try:
        client = GistClient()
        threads = client.list_threads(limit=100)
    except Exception as e:
        print_error(f"Failed to fetch threads: {e}")
        raise SystemExit(1) from None

    if filter_keyword:
        filter_lower = filter_keyword.lower()
        threads = [
            t
            for t in threads
            if filter_lower in t.name.lower() or filter_lower in t.description.lower()
        ]

    threads = threads[:limit]

    if not threads:
        print_info("No threads found.")
        if filter_keyword:
            print_info(f"Try removing the filter: --filter {filter_keyword}")
        return

    if as_json:
        output = [
            {
                "id": t.gist_id,
                "name": t.name,
                "description": t.description,
                "url": t.url,
                "created_at": t.created_at,
                "public": t.public,
            }
            for t in threads
        ]
        console.print(json.dumps(output, indent=2))
    else:
        print_info(f"Found {len(threads)} thread(s)")
        console.print()
        print_thread_table(threads)
