"""Main CLI for Threads."""

import click

from . import __version__
from .commands.list import list_threads
from .commands.open import open_thread
from .commands.prime import prime
from .commands.save import save


@click.group()
@click.version_option(version=__version__, prog_name="threads")
def cli() -> None:
    """Threads - Save and manage Claude Code sessions as GitHub Gists.

    Save your Claude Code sessions to GitHub Gists for persistence,
    sharing, and continuation across sessions.

    \b
    Quick start:
      th save --name "my-session"   Save current session
      th list                       List saved threads
      th open <gist-id>             Load a previous thread

    \b
    The SessionStart hook automatically runs 'th prime' to show
    available commands and recent threads.
    """


cli.add_command(prime)
cli.add_command(save)
cli.add_command(list_threads, name="list")
cli.add_command(open_thread, name="open")


if __name__ == "__main__":
    cli()
