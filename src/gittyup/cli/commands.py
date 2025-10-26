"""
CLI commands for Gitty Up.
"""

import logging
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from gittyup import __version__
from gittyup.core.repo_manager import RepositoryManager
from gittyup.exceptions.errors import (
    GittyUpError,
    ConfigError,
    ScanError,
    GitOperationError,
    GitNotFoundError,
    NotAGitRepoError,
    PullFailedError,
    TimeoutError,
    AuthenticationError,
    NetworkError,
    DirtyRepoError,
    MergeConflictError,
    ValidationError,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    handlers=[
        logging.FileHandler('gittyup.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

console = Console()


def setup_logging(verbose: int, quiet: bool) -> None:
    """Configure logging based on verbosity level."""
    if quiet:
        level = logging.ERROR
    elif verbose == 1:
        level = logging.INFO
    elif verbose >= 2:
        level = logging.DEBUG
    else:
        level = logging.WARNING
    
    logging.getLogger().setLevel(level)


def display_welcome() -> None:
    """Display welcome message."""
    console.print("[bold cyan]Gitty Up[/bold cyan] - Synchronizing repositories 🚀")
    console.print()


def display_configuration(target_path: Path, depth: Optional[int], dry_run: bool, 
                         skip_dirty: bool, timeout: int) -> None:
    """Display current configuration."""
    console.print(f"[dim]Scanning:[/dim] {target_path}")
    if depth:
        console.print(f"[dim]Max depth:[/dim] {depth}")
    if dry_run:
        console.print("[yellow]DRY RUN MODE[/yellow] - No changes will be made")
    if skip_dirty:
        console.print("[dim]Skipping repositories with uncommitted changes[/dim]")
    console.print(f"[dim]Timeout:[/dim] {timeout}s")
    console.print()


def display_scan_results(scan_result) -> None:
    """Display scan results."""
    if scan_result.repository_count == 0:
        console.print("[yellow]⚠️  No git repositories found[/yellow]")
        console.print(f"Searched in: {scan_result.repositories[0].path.parent if scan_result.repositories else 'unknown'}")
        return
    
    console.print(f"[green]✓[/green] Found {scan_result.repository_count} repositories")
    
    if scan_result.has_errors:
        console.print(f"[yellow]⚠️  {len(scan_result.errors)} warnings during scan[/yellow]")
        for error in scan_result.errors[:3]:  # Show first 3 errors
            console.print(f"  [dim]{error}[/dim]")
        if len(scan_result.errors) > 3:
            console.print(f"  [dim]... and {len(scan_result.errors) - 3} more[/dim]")
    
    console.print()


def display_repository_status(repositories) -> None:
    """Display repository status before pulling."""
    if not repositories:
        return
    
    table = Table(title="Repository Status", show_header=True, header_style="bold magenta")
    table.add_column("Repository", style="cyan", no_wrap=True)
    table.add_column("Branch", style="green")
    table.add_column("Status", style="yellow")
    table.add_column("Remotes", style="blue")
    
    for repo in repositories:
        status = "dirty" if repo.is_dirty else "clean"
        remotes = ", ".join(repo.remotes) if repo.remotes else "none"
        table.add_row(
            repo.name,
            repo.current_branch or "unknown",
            status,
            remotes
        )
    
    console.print(table)
    console.print()


def display_pull_progress(repositories, pull_results) -> None:
    """Display pull progress with progress bar."""
    if not repositories:
        return
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Pulling repositories...", total=len(repositories))
        
        for i, (repo, result) in enumerate(zip(repositories, pull_results)):
            # Update progress
            progress.update(task, advance=1, description=f"Pulling {repo.name}...")
            
            # Display result
            if result.success:
                if result.skipped:
                    console.print(f"[yellow]⊘[/yellow] {repo.name}: {result.message}")
                elif result.updated:
                    console.print(f"[green]✓[/green] {repo.name}: Updated")
                else:
                    console.print(f"[blue]✓[/blue] {repo.name}: Already up to date")
            else:
                console.print(f"[red]✗[/red] {repo.name}: {result.error}")


def display_summary(summary) -> None:
    """Display final summary."""
    console.print()
    
    # Create summary panel
    summary_text = Text()
    summary_text.append(f"Total repositories: {summary.total_repos}\n", style="bold")
    
    if summary.successful > 0:
        summary_text.append(f"✓ Successful: {summary.successful}\n", style="green")
    if summary.updated > 0:
        summary_text.append(f"  • Updated: {summary.updated}\n", style="green")
    if summary.up_to_date > 0:
        summary_text.append(f"  • Up to date: {summary.up_to_date}\n", style="blue")
    
    if summary.skipped > 0:
        summary_text.append(f"⊘ Skipped: {summary.skipped}\n", style="yellow")
    
    if summary.failed > 0:
        summary_text.append(f"✗ Failed: {summary.failed}\n", style="red")
        if summary.failed_repos:
            summary_text.append(f"  • {', '.join(summary.failed_repos)}\n", style="red")
    
    summary_text.append(f"\nDuration: {summary.duration:.1f}s", style="dim")
    
    panel = Panel(summary_text, title="Summary", border_style="green" if not summary.has_failures else "red")
    console.print(panel)


def handle_errors(e: Exception) -> int:
    """Handle different types of errors and return appropriate exit code."""
    if isinstance(e, GitNotFoundError):
        console.print(f"[red]❌ Error:[/red] {e.message}")
        console.print()
        console.print("[yellow]💡 Solution:[/yellow]")
        console.print(e.suggestion)
        return 1
    
    elif isinstance(e, (NotAGitRepoError, InvalidPathError)):
        console.print(f"[red]❌ Error:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 2
    
    elif isinstance(e, (PullFailedError, AuthenticationError, NetworkError, MergeConflictError)):
        console.print(f"[red]❌ Git operation failed:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 3
    
    elif isinstance(e, TimeoutError):
        console.print(f"[red]❌ Operation timed out:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 3
    
    elif isinstance(e, DirtyRepoError):
        console.print(f"[yellow]⚠️  Repository has uncommitted changes:[/yellow] {e.message}")
        console.print("[yellow]💡 Use --skip-dirty to skip repositories with changes[/yellow]")
        return 0  # Not a fatal error
    
    elif isinstance(e, (ConfigError, ValidationError)):
        console.print(f"[red]❌ Configuration error:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 1
    
    elif isinstance(e, ScanError):
        console.print(f"[red]❌ Scan error:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 2
    
    elif isinstance(e, KeyboardInterrupt):
        console.print("\n[yellow]Operation cancelled by user[/yellow]")
        return 130
    
    else:
        console.print(f"[red]❌ Unexpected error:[/red] {e}")
        logger.exception("Unexpected error occurred")
        console.print("[yellow]💡 Please report this bug with the log file: gittyup.log[/yellow]")
        return 99


@click.command()
@click.version_option(version=__version__, prog_name="gittyup")
@click.argument("path", type=click.Path(exists=True), required=False, default=".")
@click.option(
    "--depth",
    type=int,
    default=None,
    help="Maximum depth to scan (default: unlimited)",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would happen without doing it",
)
@click.option(
    "--skip-dirty",
    is_flag=True,
    help="Skip repositories with uncommitted changes",
)
@click.option(
    "--timeout",
    type=int,
    default=300,
    help="Timeout for each git pull in seconds (default: 300)",
)
@click.option(
    "--verbose",
    "-v",
    count=True,
    help="Increase output verbosity (can be used multiple times)",
)
@click.option(
    "--quiet",
    "-q",
    is_flag=True,
    help="Decrease output verbosity",
)
@click.option(
    "--no-color",
    is_flag=True,
    help="Disable colored output",
)
def cli(
    path: str,
    depth: Optional[int],
    dry_run: bool,
    skip_dirty: bool,
    timeout: int,
    verbose: int,
    quiet: bool,
    no_color: bool,
) -> None:
    """
    Gitty Up - Synchronize all your git repositories with one command.

    Recursively scans PATH for git repositories and executes 'git pull --all'
    on each one. If PATH is not provided, uses the current directory.

    Examples:

        \b
        # Update all repos in current directory
        $ gittyup

        \b
        # Update repos in specific directory
        $ gittyup /path/to/projects

        \b
        # Dry run to see what would happen
        $ gittyup --dry-run

        \b
        # Skip repos with uncommitted changes
        $ gittyup --skip-dirty
    """
    try:
        # Setup
        setup_logging(verbose, quiet)
        
        # Disable colors if requested
        if no_color:
            console.no_color = True

        # Display welcome
        display_welcome()

        # Convert path to Path object
        target_path = Path(path).resolve()

        # Display configuration
        display_configuration(target_path, depth, dry_run, skip_dirty, timeout)

        # Initialize repository manager
        manager = RepositoryManager(
            max_depth=depth,
            timeout=timeout,
            dry_run=dry_run,
            skip_dirty=skip_dirty,
        )

        # Scan for repositories
        console.print("[cyan]Scanning for repositories...[/cyan]")
        scan_result, pull_results, summary = manager.scan_and_pull(target_path)
        
        # Display scan results
        display_scan_results(scan_result)
        
        if scan_result.repository_count == 0:
            sys.exit(0)

        # Display repository status
        if verbose >= 1:
            display_repository_status(scan_result.repositories)

        # Display pull progress
        if not dry_run:
            display_pull_progress(scan_result.repositories, pull_results)
        else:
            console.print("[yellow]DRY RUN:[/yellow] Would pull the following repositories:")
            for repo in scan_result.repositories:
                console.print(f"  • {repo.name}")

        # Display summary
        display_summary(summary)

        # Exit with appropriate code
        if summary.has_failures:
            sys.exit(3)
        else:
            sys.exit(0)

    except Exception as e:
        exit_code = handle_errors(e)
        sys.exit(exit_code)


if __name__ == "__main__":
    cli()

