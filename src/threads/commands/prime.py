"""th prime - Context injection command."""

import click

from ..core.config import load_thread_records
from ..core.gist import GistClient
from ..utils.output import console

FULL_INTRO = """## Thread Management

Save and restore Claude Code sessions as GitHub Gists.

**Commands:**
- `th save --name <name>` - Save current session
- `th list` - Show saved threads
- `th open <gist-id>` - Load a previous thread

**Quick Start:**
Save this session: `th save --name "my-session"`
"""

MINIMAL_STATUS = "Thread management available. Use `th save` to checkpoint, `th list` to browse."


def get_adaptive_output() -> str:
    """Generate adaptive output based on current state."""
    try:
        local_threads = load_thread_records()
    except Exception:
        local_threads = []

    try:
        client = GistClient()
        remote_threads = client.list_threads(limit=5)
    except Exception:
        remote_threads = []

    has_threads = bool(local_threads or remote_threads)

    if not has_threads:
        return FULL_INTRO

    lines = ["## Thread Management", ""]

    if remote_threads:
        lines.append("**Recent Threads:**")
        for t in remote_threads[:3]:
            lines.append(f"- `{t.name}` ({t.created_at[:10]}) - `th open {t.gist_id[:8]}`")
        lines.append("")

    lines.extend(
        [
            "**Commands:** `th save`, `th list`, `th open <id>`",
        ]
    )

    return "\n".join(lines)


@click.command("prime")
def prime() -> None:
    """Inject AI-optimized workflow context.

    Automatically runs on session start via the SessionStart hook.
    Output adapts based on whether threads exist.
    """
    output = get_adaptive_output()
    console.print(output)
