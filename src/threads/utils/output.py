"""Output utilities for adaptive formatting."""

from typing import TYPE_CHECKING

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

if TYPE_CHECKING:
    from threads.core.gist import ThreadInfo

console = Console()


def print_error(message: str) -> None:
    """Print an error message."""
    console.print(f"[red]Error:[/red] {message}")


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"[green]{message}[/green]")


def print_info(message: str) -> None:
    """Print an info message."""
    console.print(f"[dim]{message}[/dim]")


def print_warning(message: str) -> None:
    """Print a warning message."""
    console.print(f"[yellow]Warning:[/yellow] {message}")


def print_thread_table(threads: list["ThreadInfo"], show_url: bool = True) -> None:
    """Print threads in a formatted table."""
    table = Table(show_header=True, header_style="bold")

    table.add_column("ID", style="cyan", width=12)
    table.add_column("Name", style="green")
    table.add_column("Created", style="dim")
    if show_url:
        table.add_column("URL")

    for t in threads:
        created = t.created_at[:10] if hasattr(t, "created_at") else ""
        row = [t.gist_id[:12], t.name, created]
        if show_url:
            row.append(t.url)
        table.add_row(*row)

    console.print(table)


def print_markdown(content: str) -> None:
    """Print markdown content."""
    console.print(Markdown(content))


def print_panel(content: str, title: str = "") -> None:
    """Print content in a panel."""
    console.print(Panel(content, title=title, border_style="dim"))
